# 名片的定义（`schema/`，M313）

每种名片只有一份定义，在仓库根目录的 `schema/`。数据管线和网站都读这一份：网站的类型、数据校验、名称表、图标、探索栏分组、归属规则、席位都从它来，不再各写一份（`docs/engineering.md` 第 7 条）。

| 文件 | 内容 |
|:--|:--|
| `schema/kinds/<kind>.json` | 一种名片（division、place、route、natural、party、bloc、organization、person、force、order、conflict）：名称、用哪个字段说明它是哪一类（`type`）、怎样归属（`belongs`）、必须有的图（`pictures`）、字段（`fields`）、某一类必须有或不能有的字段（`when`：`if` / `unless` 某字段取某些值，或 `lacks` 没有某些字段时）、席位（`seats`）、源文件里只供构建读的键（`inputs`）；源文件记录不是名片本身的（部队、人物、勋章、冲突），另写这条记录的形状（`source`） |
| `schema/parts/state.json` | 国家的那一组字段和席位，行政区和「像国家一样的联盟」两种名片都包含它（`include`） |
| `schema/types.json` | 几种名片共用的形状：`Seat`、`Holder`、`Legislature`、`NationFacts`、`Plates` 等 |
| `schema/enums.json` | 所有枚举值，连同中英文名称（`zh`、`en`，英文复数 `many`）、图标（`icon`）、探索栏分组（`explore`），按显示顺序排 |
| `schema/card.json` | 每张名片都有的字段：`id`、`kind`、`names`、`status` |

为什么用 JSON：Python 和 Node 都用标准库读，网站构建不用多装一个解析器；已有的几张共用表（`people-rules.json`、`layer.json`）也是 JSON。

## 类型的写法

```
str int num bool null      text（{zh, en}，两种文字都要写）     color（#RRGGBB）
id    id:place|division    一张名片的编号（限定种类）；构建时核对它确实存在、种类相符
@Name                      types.json 里的形状          #name   enums.json 里的一个枚举
T[]                        列表                        A | B   两者之一
{"字段": T, "可选?": T}     对象：封闭的，定义里没有的键就是错；键名以 ? 结尾表示可以没有
{"$list": T}  {"$map": T, "$keys": K, "$require": [...]}  {"$union": [...]}  {"$tuple": [...]}  {"$enum": [...]}  {"$const": v}
{"$extends": "@Name", ...}                           在另一个形状上加字段
{"$type": T, "$doc": "说明", "$sealed": "读取函数"}     带说明的字段；写了 $sealed 的字段只能经 src/lib/read 读
{"$retired": {"旧键": "现在怎么写"}, ...}                 对象里被迁移废掉的键：源文件再写它，--check 拒绝并给出这句话（荣誉的 zh / en，M314）
{"$type": T, "$source": T2}                          源文件里的写法和构建后不同时，T2 是源文件的写法；"$source": "built" 表示这个字段由构建写，源文件不能写
```

「必填」就是键名不带 `?`。「本来就可有可无」才写 `?`，网站遇到它不显示那一栏；不靠 `?? 0` 一类的写法补。

**必填的标准：没有它这张名片就是错的。** 两种情况算：构建一定会算出来的（位置、所属、长度、议会各项）；地图集自己的规矩要求每张都有的（每个政党有青年组织、口号、两个以上派别、三条以上主张，每个阵营有格言和宗旨，每支部队有格言、装备、兵力，这些原来就是 `world.py`、`military.py` 的检查）。「现在每张都有」不算理由：没有哪条规矩要求的（国家的 `rivals`、`culture`，组织的 `history`）是可选。只对某一类必填的写 `when`（国家必须有 `nation`、`offices`、`plates`；没有写 `na` 的行政区必须有人口、经济、人口构成；铁路的运营数据分货运、按间隔、按时刻表三种，各自的数字全部必填）。图分两种：构建自己画的（部队徽标）是必填字段；在构建之外画的（肖像、勋章图、冲突油画、企业标志）要先有名片才能画，字段可选，写在 `pictures` 里，由 `verify.py` 在完成的构建上要求。

## 从定义生成什么、谁直接读

- `npm run gen`（`scripts/gen-schema.mjs`）写出 `src/lib/schema/` 下三个文件，不手改：
  - `cards.gen.ts`：每种名片的类型、`Entity`（按 `kind` 区分的联合类型）、共用形状、枚举；封存的字段不在组件看到的类型里。
  - `tables.gen.ts`：各枚举的名称表、每种名片的名称和归属、探索栏分组、席位、封存字段。
  - `icons.gen.ts`：每种名片每一类的图标。
- `npm run check:schema`（`npm run build` 和 CI 的第一步，`check:layer` 和 `verify.py` 也跑）：生成的文件和定义对不上就失败。
- 管线不生成代码，`pipeline/atlas/schema.py` 直接读同一批 JSON：
  - `definition_errors()`（`build.py --check`）：定义自己是否自洽——引用都存在、每一类有名称、图标、探索栏分组、每种名片写明怎样归属、席位和字段里出现 `Holder` 的位置一一对应。
  - `source_errors()`（`--check`）：源文件里的每条记录按定义查到底。行政区、地点、线路、自然地物、阵营、政党、组织的记录，每个键要么是这种名片的字段（值按字段的类型逐层核对，源文件写法不同的按 `$source`），要么是它的 `inputs`；部队、人物、勋章、冲突的记录按各自的 `source` 形状核对；车牌样式按 `PlateStyle` 核对。写错的键、嵌套在里面的旧写法（车牌徽记的 `at`、企业块里的 `hq_city`）都在这里被拒绝。各模块不再有自己的键名单（`military.KEYS`、`people.CARD_KEYS`、`conflicts.KEYS`、`companies.KEYS` 已删），要带到名片上的键从定义取（`shape_keys`、`block_keys`）。`inputs` 里的键只登记名字和说明，形状由读它的代码查（`site`、`detect`、`traits` 等）。
  - `card_errors()`（`--lint`、`--text`、完整构建写 `entities.json` 之前、`verify.py`）：每张名片按它那一种的定义核对；不通过构建就停下，不写文件。
  - `values("<枚举>")`：管线里原来各自写的名单（部队类型、组织类型、语言……）都从这里取。
- `npm run test:site`：用 `scripts/schema-lib.mjs`（同一套写法的 JS 实现）把每张名片再按定义核对一遍，再跑读取层的约定。

## 席位：谁担任什么

名片上「谁担任某个职务」只有一种写法：

```yaml
head:
  title: {zh: 主席, en: Chair}
  name: {zh: 某某, en: Some One}     # 构建后带上 id（这个人有名片时）
```

每种名片在定义的 `seats` 里列出它的席位在哪里，以及担任者是哪一种：

| `holder` | 含义 |
|:--|:--|
| `card` | 这个席位给人一张人物名片（`role` 写明是哪种职务），担任者在人物登记表里，名片写好后按编号相连 |
| `listed` | 担任者在人物登记表里，但这个席位不给名片（政党的一般干部、副市长） |
| `named` | 只有名字：不进登记表，不建名片，不连链接（企业的 `chief`）；这种席位的 `name` 类型是 `text`，不能带编号 |

是否登记、是否要名片由这一栏决定，不看键名。构建按这一栏把关（`people.seat_errors`，在 `build.py` 的 `hold_to_schema` 里，`--text` 和完整构建遇到就停，`--lint` 列出，`verify.py` 再查）：`named` 的名字如果是登记表里的人，报错；`card`、`listed` 的担任者不在登记表里，报错；`card` 的担任者还没有人物名片，或席位上没带编号，报错。席位没有自己的头衔时，定义可以给一个通用的（`title_default`，如「反对党领袖」），由构建写进名片，网站只读 `title` 一个字段。`pipeline/atlas/people.py` 和网站的 `src/lib/read/seats.ts` 都按 `seats` 找人，不再满名片找叫 `name` 的键。定义里任何写 `Holder` 的地方没有列进 `seats`，`--check` 报错。网站画席位只用 `src/components/Seat.tsx`（`seatRow`、`PersonName`）。

部长一行以部门为题（`ministry`），法官是法院之下的一串 `Holder`（没有各自的头衔），席位里用 `title` 一栏写明。

## 一个概念一种写法

| 概念 | 写法 |
|:--|:--|
| 总部 | `hq` 一律是地点（大楼、基地）；`hq_in` 一律是行政区（城市、区，部队也可以是国家）。部队两者至少写一个 |
| 属于哪里 | 构建产出 `state`、`ancestors`、`spans`（M312）。源文件里：行政区写 `parent`（上一级行政区），地点写 `in`（所在的行政区），人物、部队写 `state`，不参加选举的政党写 `state`，组织写 `based`（活动所在的行政区，可以是一座城），勋章写 `issuer`（颁授者）。`parent` 也用于同类的上级：部队的上级部队、企业的母公司 |
| `at` | 只表示「在哪张名片上」（政党在某地的席位、分支、职务，气候所取的区）。地点的固定位置写 `at_km`（只供构建读），车牌徽记靠哪一边写 `align` |
| 首都 | `capital` 一律是地图上的城市编号；首都不在地图上的（中国、美国）写 `capital_name: {zh, en}` |

## 正文里的数字和纪录（M314）

构建量出来的数（线路长度、最长的桥隧、岛屿面积、山峰海拔……）、部队的兵力和「世界最长的……」这样的纪录，正文里不手写，写**记号**，由构建填入（`pipeline/atlas/figures.py`）。
和 `[[编号]]` 链接记号是同一种做法：正文里没有那个数，地形或线路一改，名片上的数跟着改，中英文也不会各说各的。记号可以写在任何一种名片的正文里（线路、地物、行政区、地点、部队、人物、组织、政党、勋章、冲突、阵营）。

| 记号 | 填入 |
|:--|:--|
| `{{stats.length_km~10}}` | 本名片的字段，四舍五入到 10；`~10-` 向下取（「两百四十多」「over 240」），`~10+` 向上取（「近 30」「nearly 30」） |
| `{{rte_xxxxxx.structures.bridge.km~1}}`、`{{mil_xxxxxx.force.strength}}` | 另一张名片的字段（前面加它的编号） |
| `{{stats.area_km2_mapped/10000~0.01}}` | 先换算（`/` 或 `*`）再取整：「2.95 万平方公里」 |
| `{{structures.bridge.names}}` | 文字字段：按正文的语言取名称（线路最长的桥、隧道、防雪棚的名字） |
| `{{record:longest_bridge@world}}` | 本名片持有的纪录，连范围一起写出：「世界最长的桥梁」「longest bridge in the world」 |
| `{{record:longest_tunnel@region:name}}` | 地区的纪录，用地区的另一种叫法：「伊尔马拉岛最长的隧道」「longest tunnel on Ilmara」 |
| `{{rte_xxxxxx.record:longest_bridge@world}}` | 别的名片持有的纪录（写明是谁的） |

- 数字只出数字，单位照常写在正文里：`全长约 {{stats.length_km~10}} 公里`。`~` 后面是取整的步长（`1000`、`10`、`1`、`0.1`……），小数位数随步长；不写就是字段原值。中文不加千位分隔，英文加。
- 路径是那张名片上的字段，必须是数字或 `{zh, en}` 文字。写错路径、编号或记号的格式，`build.py --check` 报错并指出名片、字段和记号（对每一种名片都查）；构建时字段不存在（这条线没有隧道），构建停下。任何名片上都不会留下 `{{`（构建、`verify.py`、`npm run test:site` 都查）。
- 记号在两种构建的同一处填入：所有名片都建好、各自的归属算定之后，核对事实和写文件之前。

**纪录是字段。** 持有纪录的名片写：

```yaml
records: [{record: longest_bridge, scope: world}, {record: longest_tunnel, scope: region}]
```

- `record` 是 `schema/enums.json` 的 `record_kind`（中英文名称，和 `also`：同一纪录的别的说法）；每种纪录量什么、谁参加比较写在 `figures.py` 的 `RECORDS` 一张表里。新的一种纪录：两处各加一行，`npm run gen`；对不上 `--check` 报错。
- `scope` 是 `world` 或 `region`（名片所在的地区，`world/generator/<地区>.yaml`）。**范围的词由记号写出**，所以正文说的范围就是构建核对的范围。世界的词在 `record_scope` 枚举的 `called` 里；地区的词在它的生成器文件的 `called` 里，每个地区都要写：

  ```yaml
  called:
    word: { zh: 全岛, en: on the island }        # {{record:…@region}} 用它
    name: { zh: 伊尔马拉岛, en: on Ilmara }       # {{record:…@region:name}}
    its: { zh: 全岛, en: "island's" }             # 以 's 结尾的英文写在纪录名称前面：the island's longest tunnel
    also: { zh: { 岛上: word, 本岛: word } }      # 别的说法：记号不写它，正文里写在纪录名称前会被拒绝
  ```

  `word` 必填，其余的形式（`name`、`its`、`names`……）按正文需要加，记号用 `@region:<形式>` 点名。
- 构建核对（`record_errors`）：声明的纪录确实成立（范围内没有更好的；地区的纪录要求名片只在一个地区里）；名片自己的中英文正文里都有不带编号的记号；不带编号的记号只能出现在声明了它的名片上；带编号的记号所指的名片确实持有这条纪录（由构建直接量，不要求那张名片自己声明）。

**旧写法被拒绝**（`quote_errors`、`claim_errors`；它们不是事实的来源，只是不让写成旧样子）：

- 手写了构建已有的数。只读源文件的句式：线路正文里紧跟本线名称、或在简介第一句里的「全长约 N 公里」「有 / 长达 / 绵延 N 公里」，英文第一句以「, about N km.」「, about N km in about an hour」收尾；`{{structures.….names}}` 旁边（同一分句、紧接的分句或英文同一句内）任何写法的「N 公里」；「X 桥长约 N 公里，是全线最长的桥」；「N 座跨河桥」「跨越河流 N 次」；自然地物简介第一句里的平方公里数（只有一种面积的地物）、「长约 / 全长 / 宽约 N 公里」「海拔 N 米」和英文的 N km long、N km wide、rising to N m、averaging N m；`wonder` 里与所声明纪录同单位的数。完整的表是 `figures.quotes`。
- 手写了线路最长的桥、隧道、防雪棚的名字（带不带长度都算）：写 `{{structures.<kind>.names}}`。这一条读的是构建定的名字。
- 手写了部队的兵力（`figures.headcounts`，只读源文件）：部队自己的正文里等于 `strength` 的人数（N 人、N 名、N troops / personnel / strong……），或「全团 / 全旅 / 全队…… N 人」「兵力 N」；任何名片的正文里，和 `[[mil_…]]` 链接同一句、等于那支部队兵力的人数。写 `{{force.strength}}`、`{{mil_….force.strength}}`。
- 用文字声称纪录：范围的词（世界的和本名片所在地区的 `called`、`also`，中文后面可带「上、内、的」）紧接一种纪录的名称或它的 `also`；英文是名称后跟范围的词，或前面是 world's、island's 这类。带「之一、仅次于、第二、之外、曾是」或英文序数词、after 的不算声称。对每一种名片的正文都查。
- 范围的词写在纪录记号旁边（`世界上{{record:…@region}}`）：范围由记号写。
- 线路、自然地物、行政区的 `wonder` 里不在记号内的「最长、最短、最快、最高、最大」（longest … largest）。
- 查不出的：用汉字写的数（全长约七百公里；但英文那边的数被构建纠正时，迁移把汉字也换成了记号）；上面没列的句式；提到别的名片的数而不写记号（兵力除外）；`RECORDS` 里没有的纪录说法（世界最大的公共食堂这类量不了的，仍是 `wonder` 里的文字）；群岛领地里说某一座岛的「全岛」（那里地区的词是「领地」）；由地区构建从生成器的 `lines` 画出的地铁线（没有自己的源记录，`cardcheck.check_generated_line_records`，留到 M316）。
- 查出来而一时定不了的列在 `world/registry/debt.yaml` 的 `figure_in_prose`（一张名片的一个字段算一条）、`record_in_prose`，逐条的说明在 `docs/debt/figure-conflicts.md`，M317 清空。

## 加一个字段

1. 在 `schema/kinds/<kind>.json` 的 `fields` 里加一行（共用的形状加在 `types.json`）。可有可无的键名加 `?`。
2. `npm run gen`。
3. 照 `npx tsc --noEmit -p .` 和 `python pipeline/build.py --lint` 的报错补齐：必填字段缺的名片会逐类列出。
4. 行政区、地点、线路、自然地物、阵营的源文件键会原样进名片；政党、组织、人物、部队、勋章、冲突由各自的模块（`politics.py`、`people.py`、`military.py` 等）组装，要在那里把键带上。地区构建出的名片要刷新这个键，把它加进 `world.py` 的 `TEXT_KEYS` 或跑一次完整构建（`--text` 会提示）。

## 加一种枚举值（新的部队类型、地点类型、语言……）

在 `schema/enums.json` 对应的枚举里加一行，写中英文名称；是名片的类型的话还要有图标（自己的或整个枚举的）和探索栏分组（或 `null`）。`npm run gen`。别处不用再登记。旗帜的图样、构图、纹章和路牌符号也是枚举：加了名字没有画，网站编译不过或 `test:site` 不过。

## 加一种名片

1. 新建 `schema/kinds/<kind>.json`：`name`、`type`（字段和枚举）、`belongs`、`pictures`、`fields`、`seats`；类型的枚举写进 `enums.json`。
2. `npm run gen`，然后 `tsc` 会指出必须改的地方（2026-12-30 演练的结果，共六处）：`src/lib/read/names.ts`（它的类型名用哪张表）；`src/components/InfoCard.tsx` 两处（名片顶部的数字、名片正文各节，后者用 `assertNever` 收尾，没写这种名片的正文编译不过）；`src/components/SearchBox.tsx` 三处（探索栏分组的标题、分组放进哪个大类、这个分组的列表）。
3. 管线里写生成这种名片的模块（参照 `orders.py`、`conflicts.py`），在 `build.py` 的两条路径里调用；归属规则自动生效（`belong.py` 读 `belongs`）。
4. 源文件的记录不是名片本身时，在定义里写 `source`；加载和检查接进 `world.py` 的 `_source_key_errors`。
