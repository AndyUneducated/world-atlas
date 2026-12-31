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

是否登记、是否要名片由这一栏决定，不看键名。构建按这一栏把关（`people.seat_errors`，登记在 `atlas/checks.py`，`--text` 和完整构建遇到就停，`--lint` 列出，`verify.py` 再查）：`named` 的名字如果是登记表里的人，报错；`card`、`listed` 的担任者不在登记表里，报错；`card` 的担任者还没有人物名片，或席位上没带编号，报错。席位没有自己的头衔时，定义可以给一个通用的（`title_default`，如「反对党领袖」），由构建写进名片，网站只读 `title` 一个字段。`pipeline/atlas/people.py` 和网站的 `src/lib/read/seats.ts` 都按 `seats` 找人，不再满名片找叫 `name` 的键。定义里任何写 `Holder` 的地方没有列进 `seats`，`--check` 报错。网站画席位只用 `src/components/Seat.tsx`（`seatRow`、`PersonName`）。

部长一行以部门为题（`ministry`），法官是法院之下的一串 `Holder`（没有各自的头衔），席位里用 `title` 一栏写明。

**席位归哪个党**（M317）：政府首脑、副职和各部部长的席位带 `party`。源文件一般不写，构建按执政各党分配（首脑归第一执政党，副职归它的第一个伙伴，各部按议席分）；确实不按这条规则的席位（两党共同推举的议长出自第三个党），在国家记录的 `nation.executive.head` 或 `deputy` 上写 `party: pty_…`（`GovernmentSeatWritten`），构建以它为准。检查 `partyorg.seat_party_errors`：每个席位名下的政党都是本国的政党；`people.party_errors`：席位的党是任职者 `member_of` 里的党。组织、政党负责人的席位不接受 `party`。

## 一个概念一种写法

| 概念 | 写法 |
|:--|:--|
| 总部 | `hq` 一律是地点（大楼、基地）；`hq_in` 一律是行政区（城市、区，部队也可以是国家）。部队两者至少写一个 |
| 属于哪里 | 构建产出 `state`、`ancestors`、`spans`（M312）。源文件里：行政区写 `parent`（上一级行政区），地点写 `in`（所在的行政区），人物、部队写 `state`，不参加选举的政党写 `state`，组织写 `based`（活动所在的行政区，可以是一座城），勋章写 `issuer`（颁授者）。`parent` 也用于同类的上级：部队的上级部队、企业的母公司 |
| `at` | 只表示「在哪张名片上」（政党在某地的席位、分支、职务，气候所取的区）。地点的固定位置写 `at_km`（只供构建读），车牌徽记靠哪一边写 `align` |
| 首都 | `capital` 一律是地图上的城市编号；不画在地图上的国家（`off_map`）写 `capital_name: {zh, en}` |
| 一级单位是哪一种 | `unit_type`（枚举：领地、自治州、省、自治区、殖民地、占领区），名片的类型、首府和区花省花的叫法都从它来（M315，原来的 `title`、`emblems_as` 两处文字删除） |
| 车站是哪一种 | `serves`（枚举 `station_service`：铁路 / 地铁），每座车站必填；不看 `source` |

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
- 记号在名片阶段的同一步填入（`cardstage.py` 的 `figures-in-text`）：所有名片都建好、各自的归属算定之后，核对事实和写文件之前。生成的地铁线也一样（M316：它在 `world/generator/<地区>.yaml` 里的记录是它正文的源记录，可以写记号和 `records`）。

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
- M314 查出来而当时定不了的（`figure_in_prose` 12 条、`record_in_prose` 2 条）已在 M317 全部改掉，这两类欠账清空，不能再回来：新写的正文出同样的错直接报错（`docs/debt/figure-conflicts.md` 记着是怎样改的）。

## 国家和地区的特性（M315）

一个国家、一块领地、一个地区做得和别处不一样的地方，都是它自己记录上的数据，或一张以国家为键的登记表里的一条；**代码里不出现任何国家、领地、阵营、地区的编号、名字和编号前缀**（`docs/engineering.md` 第 6 条）。每项特性只有一个出处：

| 特性 | 写在哪（唯一出处） | 谁必须有 | 管线怎么读 | 网站怎么读 |
|:--|:--|:--|:--|:--|
| 不画在地图上 | 写在哪个文件：`world/registry/countries.yaml` 就是这些国家的登记表，在里面就是；源文件不写别的。构建在它们的名片上写 `off_map: true` 给网站读（源文件写这个键 `--check` 拒绝） | — | `World.off_map(id)`、`World.off_map_states()` | `offMap(e)` |
| 公路体系 `road_system` | 国家级单位的记录：地图上的每个国家；不在地图上的国家的每块领地；不在地图上的国家自己只在有归它名下的公路时写 | 地图上的全部国家级单位；名下有公路的 | `traits.road_system_of` | `roadClass(data, route)`、`roadClasses()` |
| 一级单位的种类 `unit_type` | 一级单位（`dependency`）的记录 | 全部一级单位 | `schema.names("unit_type")` | `unitWords(e, 哪个词, lang)` |
| 国名用的词 | `schema/card.json` 的 `generic_name_words.terms`：每个词的中文和英文（共和国 / Republic、国家 / National、群岛 / Islands……）。同一张表给代码检查提供中文词尾和普通英文词（`atlas/namewords.py`） | 国家、领地、一级单位全称里的政体词、修饰词和地形词；专名（地名、族名）不登记 | `traits.name_errors`、`codecheck` | — |
| 是不是军事强国 `traits.military_power: true / false` | 国家记录 | 每个写了 `traits` 的国家（不写不算「不是」，`--check` 报错） | `military.annotate` | — |
| 街名的语言 `street_names: {people, words}` | 国家记录 | 生成器 `streets.nation_naming` 点名的国家 | `World.street_naming` | — |
| 番号怎样排、公路编号里不连排的 | `world/registry/numbering.yaml`（`system`、`absent`；`roads`） | 有话要说的国家 | `military.numbering`、`traits.road_refs` | — |
| 军衔序列：军官 `ranks`、士官级 `enlisted_ranks` | 该国武装力量或军种的部队记录（`world/military/`） | 有部队的国家要有 `ranks`；有人写 `rank_standing: enlisted` 的国家要有 `enlisted_ranks` | `military.rank_errors` | — |
| 体制家族 `nation.regime`（M324） | 国家记录的 `nation` | 有部队的每个国家（九个家族之一，`schema/enums.json` 的 `regime`） | `ranks.stated` | — |
| 体制家族，用在人物履历上（M318） | 同一个字段：国家的 `nation.regime`；不在地图上的国家的领地没有 `nation`，写在自己记录的 `regime` 上（别的记录写了 `--check` 拒绝） | 有人物名片的每个国家级单位 | `traits.regime_of`（`careers.bands`） | — |
| 成立年份 `founded`（M318） | 国家级单位的记录（顶层的 `founded`，和联盟、组织、政党的写法一样；城镇的年代是另一回事，写 `traits.founded`）；政党的记录 | 每个国家级单位；每个政党 | `careers.founded_of`（任职和履历条目不早于所在机构的成立年份） | 政党名片显示成立年份 |
| 人物履历的比例带（M318） | `world/people/careers.yaml`：十三项指标各按谁算、九个体制家族各自的带和条数、`conditions`（受战争影响的国家流亡的带，名单里的国家必须是冲突名片的一方） | 九个家族各写全十三项 | `careers.bands`、`careers.share_errors` | — |
| 人物算哪一类人（M318） | `schema/enums.json` `person_role` 各值的 `careers`：`forces` / `elected` / `civil` | 每个值 | `careers.population` | — |
| 战役奖章为哪场战争颁发 `conflict`（M318） | 勋章记录 | 只为一场战争颁发的奖章 | `careers.award_errors`、`careers.career_errors` 第 18 条 | — |
| 正规兵力：`regular: true / false`（M324） | 每支没有上级的部队的记录；国家的 `nation.military.active` 必须等于写 `true` 的部队兵力之和 | 每支没有上级的部队必写，别的部队不能写 | `ranks.errors` | — |
| 军衔膨胀的那句话 `nation.military.rank_inflation: {zh, en}`（M324） | 国家记录的 `nation.military` | 只有故意超出本档的国家；写了而没有超出，报错 | `ranks.stated`、`ranks.errors` | `Nation.tsx` 在「军事」一栏显示 |
| 将官级的档次 `ranks[].grade`，特设 `personal`、取消 `until`、专用服装 `uniform`；没有将官级 `ranks_ungraded: below_general`（M324） | 军衔序列所在的部队记录 | 每张序列：相当于将官的每一级写档次（自有称号按相当于什么写），或写明没有 | `ranks.ladders`、`ranks.generals`、`pictures.rank_dress` | `Force.tsx` 把取消的一级标出年份 |
| 将官人数和最高军衔的规定（M324） | `world/registry/rank-bands.yaml`：按兵力分档的最高军衔上下限、每千人的将官数、各体制家族用哪一组 | 九个家族各指一组 | `ranks.band`、`ranks.errors`（`--check`） | — |
| 国家名片上每支部队的军种 `nation.military.forces[].branches`（M324） | 不写：构建从部队名片的 `branch` 取（`military.write_branches`），源文件里写了 `--check` 拒绝 | — | `military.write_branches` | `Nation.tsx` 照旧读名片 |
| 哪些类型的部队是指挥机关 `commands: true`（M324） | `schema/enums.json` 的 `force_type` 各值 | 只有它们能写 `strength_apart: {as: under_command}` | `military.strength_errors` | — |
| 人物和部队的文件名词干 | `world/registry/files.yaml` | 有人物名片或部队的每个国家和领地 | `filing.py`（`World.file_stems`） | — |
| 车牌 | `world/registry/plates.yaml` | 地图上的每个国家 | `plates.py` | `LicencePlate` |
| 旗帜体系（色板、比例；`real_models`、`place_flags`） | `world/registry/flag-system.yaml` | 每个国家级单位都有一条；每条的编号必须是存在的国家、行政区或阵营；有旗记录写了 `real_model: <国家>` 时那个国家必须有 `real_models: true` | `flagcheck.py` | — |
| 取名（`langs` 各语言的比例、层 `state_layer` / `layers` / `clans`、`double_surname`） | `world/names/profiles.yaml` | 地图上的每个国家；`langs` 必写；`langs` 里有双姓语言（现在是西语）的必写 `double_surname`（都用双姓写 1） | `naming.py` | — |
| 头衔和荣誉的规矩（`pomp`、`cult`） | `world/people/honours.yaml` | 地图上的每个国家，两项都必写 | `people.py` | — |
| 一种语言的叫法和取名法 | `world/names/languages.yaml`，每种语言一行 | 每种语言（`name_lang` 的值和只用于人名的 ja、pli、foreign），每一项都要写，没有这个词就写 `null` | `languages.py`（`row`、`named`） | — |
| 肖像的穿着和背景 | `world/people/looks.yaml` | 地图上的每个国家 | 肖像工具 | — |
| 地区：土地叫什么 | 根是岛或领地：根名片的 `names`；根是不控制土地的国家：生成器的 `island_names` | 每个地区 | `traits.region_records` | `landName(region, lang)` |
| 地区：纪录范围的词 `called` | 生成器 | 每个地区 | `figures.py` | — |
| 地区：比较基准 `yardstick: true` | 生成器 | 恰好一个地区 | `verify.check_island_parity` | — |
| 地区：上面有哪些国家 | 构建算出，写进 `manifest.json` 的 `regions[].states` | — | `traits.region_records` | `regionOf`、`sharedLands`、`isShared` |

- **公路体系**（`schema/enums.json` 的 `road_system`）：每个体系给它用到的每一级公路（`network`）一个名称（名片上的类型）和一个 `heading`（探索栏的小标题）。一条公路按它所在国家的体系称呼（跨国的按所跨的第一个国家，所跨各国必须同一体系）。体系没有命名的那一级，这个国家就不能有这样的公路，构建报错。新的叫法：在枚举里加一个体系，`npm run gen`。
- **一级单位的种类**（`unit_type`）：每个值带名称和 `words`（`capital` 首府、`emblems` 区花省花的前缀、`adjective` 给它的机构起名用的词如「州委员会」的「州」；自己就是国家级单位的那几种还要有 `election`、`seats`、`self_rule`、`leaders`、`parliaments`、`counted`；`local_party` 是它的政党怎样称呼地方党部，政党类型的模板用到而没有这个词时构建报错）。政党类型 `convention`（代表大会加委员会的政党，原名 `us`）的机构名和职务名里的「州」「县党部」都从这里取。
- **语言的一行**（`world/names/languages.yaml`，M315）：车站、货运站、地铁线在这种语言里怎么叫（`station`、`freight_station`、`metro_line`），城市名用来给车站命名时去掉的词尾（`city_endings`；一个地区自己的词尾，比如城市名后面带的岛名，写在该地区生成器的 `city_endings`），街名的拼法（`street`：`stem_first` / `word_first` / `compound`），人名的组成（`person.form`）和适用的取名规则（`person.rules`，规则是 `naming.py` 里按名字登记的函数），按规则音译成中文的规则（`zh_spelling`）。没有的词写 `null`，这是明说「这种语言没有这个叫法」，不是默认值；少一行或少一项 `--check` 报错。代码里不再有按语言代码写的分支和表。
- **没有默认值**：代码读一项特性时不给「没写就当作……」的值。`military_power`、`double_surname`、`pomp`、`cult`、`langs`、有部队的国家的 `nation.regime`、每支没有上级的部队的 `regular` 都必须写明；只有「许可」是不写就等于没有（`real_models`、`place_flags`），「偏离常规才写」的是档案里的层和比例（`layers`、`clans`、`diaspora`、`village_share` 等，不写就是这个国家没有这种人名）。
- **缺了怎样报错**：`pipeline/atlas/traits.py` 的 `errors`（`build.py --check`）逐个国家、逐项核对，报错写明国家的编号和名称、缺哪一项、写在哪个文件；`card_errors`（构建和 `verify.py`，登记在 `facts.checks()`）查建好的名片：每条有名片的公路是它所在国家的体系命名的一级，车站的 `serves` 和所停线路一致，每个地图上的国家级单位都在一个地区里，`world/quotes.json`（载入时显示的句子）里的每个编号都是名片、抄的名字和名片一致。
- **代码里不点名**：`pipeline/atlas/codecheck.py`（`build.py --check`、`verify.py`）。
  - 查哪里：`pipeline/`、`src/`、`scripts/` 下的 `.py`、`.ts`、`.tsx`、`.mjs`、`.json`，加 `vite.config.ts`、`index.html`；每个文件里的字符串、正则字面量、标识符、数字（注释和文档字符串不查），并排或用 `+` 拼起来的字符串合起来再查一遍；文件名也查。不查 `pipeline/tools/migrations/`、生成的 `src/lib/schema/` 和登记表自己。
  - 查什么（都从数据里取，新地区的名字加进来当天就在查）：名片编号和拆开写的编号标记（`country` 旁边有 `split`、`startswith`）；每个国家、一级单位、阵营、政党国际、地区土地的**每一种语言**的名称和简称，不分大小写；中文名去掉通用词尾后的词干（拉诺瓦岛 → 拉诺瓦）；名称里不是普通词的每个词（People's Republic of China 的 China）和它的变形（Chinese）；能认出一个国家的代码（ISO 3166-1、三字母代码、数字代码、陆块码、地区的键）。哪些是普通词、哪些是通用词尾，写在 `schema/card.json` 的 `generic_name_words`。数据里没有「某国人」这样的称呼，用变形代替。
  - 枚举值不豁免：旗的图样以国家命名（`china`），代码里拿它来比较就是在认国家。
  - 例外只有登记过的 `scripts/state-names.json`：每条写文件、名字、理由，以及**它所在的那一行原文**（`line`）或**在这个文件里出现的次数**（`count`），不能登记整个文件。同一个文件里再多用一次就不过；登记了而对不上的也不过。现有 81 条：各国国旗、领地旗、车牌徽记的画（表的键和画它的函数，62 条按次数）、语言和货币的写法（`zh-CN`、`US$`）、现实地名和族裔词的拒绝名单、旧代码的拒绝名单、标准的名称 ISO。
  - `npm run check:layer` 对 `src/` 再查一遍不需要读数据的部分（编号字面值和 `country:`）。
- **加一项特性**：写在记录上 → 在 `schema/`（字段或枚举）或所在登记表的检查里定义 → 在上表和 `traits.py` 加一行 → 读取函数写在 `traits.py`（管线）和 `src/lib/read/region.ts`（网站）。

## 全称和简称（M323）

国家、领地、一级单位、阵营和政党国际的名字写两样：`names`（全称）和 `short_names`（简称，可以没有）。`build.py --check` 查两条（`traits.name_errors`）：

1. **全称两种文字说的是同一件事**，查每个国家、登记的国家（中国、美国）和一级单位，有没有简称都查。国名用的词只有一张表：`schema/card.json` 的 `generic_name_words.terms`，每行 `{zh, en: [英文的一种或几种说法]}`，收政体词（共和国、联邦、王国、自由邦……）、修饰词（国家、民族、人民、伊斯兰、拯救……）和地形词（群岛、岛、海岸、高原、谷、湖……）。中文全称里出现的表中词，英文全称里必须有它的英文；英文全称里出现的，中文也必须有；除去这些词以后，两边要么都还有专名，要么都没有。中文全称按所有可能的切法读（表里的词只要整个出现就一定被读到，单独读或读在更长的词里：「太阳神国度」读成 太阳神 + 国度），有一种读法和英文全称逐词对得上就通过。原来「梅纳瓦利国家拯救共和国」的英文没有 National，「伊瓦洛自由公社联合会」的英文没有 Federation，M323 补上了。
   - 地名里正好含有表中词的（「北维京岛」里的「岛」，一个叫「自由港」的地方）：简称如果整个出现在中英文全称里，就当作这块土地的名字整体读，不拆开。所以这样的国家要写简称。
   - 新国名用了表里没有的政体词或修饰词：把它加进这张表（一处，代码检查和这条检查同时认得）。
2. **简称由全称构成**，查每个写了简称的国家、领地、阵营和政党国际。中文简称的每个字按顺序出现在中文全称里（「中国」之于「中华人民共和国」，「法王国」之于「转轮无边法王国」）；英文简称的每个词是英文全称里的词，或同一个词的另一种形式。「另一种形式」只有一条规则（`namewords.word_forms`，代码检查认国名的变形用的是同一条）：复数 s，或去掉词尾元音后的词干（至少四个字母）加上 -n、-an、-ian、-ese、-i、-ite、-ish、-er 一类词尾（Tsimarovo / Tsimarovan）。带着全称里没有的字的简称不通过：原来「民族军团国」简称「大天使国」，M323 把全称改成了「大天使米迦勒民族军团国」。

检查看不见的，都是有意写明的限度：专名本身是否对应（「拉诺瓦」和 Ranova 不比较；被当作土地名字的简称也不再拆开核对）；表里没有登记的词；第三种文字的名字；阵营和政党国际的全称（它们用的是另一类词，只查简称）；企业、组织、政党的简称（商号或另一类缩写，不查）；中文简称只查字序，用全称里的字拼出的不好的缩写查不出（「转轮王国」按这条是通过的）；词干不足四个字母的词形变化认不出（Peru / Peruvian），遇到时把简称写成全称里的原词。

改国名用迁移脚本整体替换（`pipeline/tools/migrations/m323_names.py` 是样子）：全称只写在国家记录的 `names` 和本国概况的第一句，别处用简称或通行的中间称呼。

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
3. 管线里写生成这种名片的模块（参照 `orders.py`、`conflicts.py`），在 `pipeline/atlas/cardstage.py` 登记成一步（`@step("cards", reads=…, writes=("cards", "kind:<kind>"))`；M316 起只有一条流水线，登记一次，完整构建、`--text`、`--lint` 都会跑到）；它的检查在 `atlas/checks.py` 加一行；归属规则自动生效（`belong.py` 读 `belongs`）。
4. 源文件的记录不是名片本身时，在定义里写 `source`；加载和检查接进 `world.py` 的 `_source_key_errors`。
