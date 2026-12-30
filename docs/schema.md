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
