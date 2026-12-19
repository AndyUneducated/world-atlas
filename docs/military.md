# 武装力量名片编写规范（M229）

每个国家的武装力量写在 `world/military/<国家>.yaml`（`forces:` 列表），指挥官的人物名片写在
`world/people/cards/<国家>-mil.yaml`。样板：`world/military/republic-of-severna.yaml` 和
`world/people/cards/republic-of-severna-mil.yaml`。

## 范围：做到 L2

| 层级 | 是什么 | 例子 |
|---|---|---|
| L0 | 国家名片「军事」一栏列出的每一支武装力量，无 `parent` | 塞韦尔纳国防军、海岸警卫队、维和营 |
| L1 | 军种和独立部队 | 陆军、海军、空军、总统卫队、宪兵、边防部队 |
| L2 | 军区、战区、舰队、集团军、军；没有师的小国写到旅 | 北部军区、近海舰队、第 1 集团军、北方旅 |

不写 L3（师、旅、团以下的驻军），除非小国本来就只有旅。

- L0 的中文名必须和国家名片 `nation.military.forces` 里的名字**完全一致**，一一对应（构建会检查）。
- 规模参考：大国 15–30 张，中等国家 6–12 张，小国 2–5 张。小国可以只有 L0。

## 字段

```yaml
- id: mil_xxxxxx              # python pipeline/new_id.py mil 5
  state: div_xxxxxx           # 国家
  parent: mil_yyyyyy          # 上级；L0 没有
  type: service               # 见下表
  names: {zh: …, en: …}       # 可加本地语言名，与人物名片 local 同样的语言标签
  aliases: {zh: [...], en: [...]}   # 正文里出现就自动链接的别名；全世界唯一，≥3 个汉字
  founded: "2017.09"          # YYYY 或 'YYYY.MM'，不晚于 2050
  hq: poi_/div_/bld_…         # 司令部所在地点，必须在本国
  zone: [div_…]               # 防区：本国行政区列表，地图上画成一块；可省略
  colour: "#5B7F95"           # 有防区就要给颜色；同一国家的相邻防区颜色要分得开
  garrisons: [poi_…]          # 驻地：本国的军事地点（基地、营地、军械库、雷达站）
  strength: 3600              # 兵力（人）
  commander: {title: {zh, en}, name: {zh, en}}   # 必填，指挥官要有人物名片
  offices: [{title, name}]    # 政委、参谋长、军士长、随军教士等要职；可省略，不需要名片
  motto: {zh, en}             # 口号或格言，必填；可以和上级、本国共用，也可以个性化
  titles: [{zh, en}]          # 荣誉称号（「近卫」「红旗」「冰川谷旅」…）
  honours: [{zh, en}]         # 集体勋章：每一行写出本国勋章名片上的勋章名，构建自动链接
  ranks: [{zh, en}]           # 军衔序列，只写在 L0 或 L1（海军等另有军衔时）
  uniform: {zh, en, prompt}   # 军服；prompt 是给头像画师的英文描述
  equipment: {zh, en}         # 主要装备，必填
  notes: {zh, en}             # 简介，必填，3–6 句
  flag: …                     # 可选，军旗，格式同政党旗
```

`type`：armed_forces 武装力量、service 军种、guard 警卫部队、special 特种部队、border 边防、
coast_guard 海岸警卫队、gendarmerie 宪兵、militia 民兵、peacekeeping 维和、theatre 战区、district 军区、
command 司令部、fleet 舰队、flotilla 区舰队、army 集团军、corps 军、division 师、brigade 旅、
air_command 空军司令部、other。

## 防区

- 军区、战区、舰队等有防区的写 `zone`，用本国的行政区 id（省、市或区）。
- 特种部队、警卫部队、总部直属单位、维和部队可以没有防区；一个地方也可以没有任何部队的防区。
- 同一层级的防区最好不重叠；L1 一般不写防区，由 L2 分区。

## 指挥官

- 每张部队名片的指挥官都要有人物名片。已经有名片的人（国家名片「要职」里的总参谋长、国防军司令等）直接沿用，
  确认他的 `posts` 里有这个职务名。
- 新人物：`python pipeline/new_id.py per N` 取号，用登记脚本写进 `world/people/registry.yaml`
  （`written: true`），名片写进 `<国家>-mil.yaml`。
- 名片丰富程度和其他人物一样：完整的出生、学历、逐级任职履历（写到营、旅、军区一级的具体单位名），
  现任职务，党籍，3–6 句的简介，勋章，外貌 `look`。
- `rank` 必填，必须出自本国军衔序列（构建检查）。将官人数与军队规模相称：小国最高可能只是上校、准将。
- 履历里写到的部队名如果正好是某张部队名片的名字或别名，网站会自动链接。

## 军服和军衔

- 每个国家 L0 写一套军衔序列；海军、海岸警卫队、宪兵等有独立军衔的在 L1 另写。
- 每个军种写 `uniform`：颜色、帽子、徽章、勋表，体现本国特色；`prompt` 用英文，头像按指挥官所属部队
  往上找第一套军服来画，再加上军衔标志。
- 同一国家内部一致：同一军种的军服、帽徽、军衔叫法前后一致；与国家名片、`looks.yaml` 里的军装描述不冲突。
- 世界多样：英式、法式、苏式、美式、德式、中式、伊斯兰、宫廷、游击队、雇佣军、宗教骑士团……各有各的样子。
- 齐马罗沃和民族军团国可以使用真实法西斯军服和符号（DECISIONS 2026-12-18）。

## 时间线

- 今年是 2050 年。大分裂 2017 年，各国 2017–2018 年立国；其他战争年份以 DECISIONS、各国名片和区域文档为准。
- 部队的组建年份、指挥官任职年份、勋章年份不得早于国家和勋章本身。

## 检查

```bash
.venv/bin/python /path/to/milcheck.py div_xxxxxx   # 只检查，不写文件
```

英文里有逗号的文字（如 `Commander, US Pacific Fleet`）必须加引号，否则 YAML 会把逗号后的半句读成另一个键（verify 会查出）。

构建时（`build.py --text` 或完整构建）会再查一遍：名称和别名、上下级、层级不超过 L2、司令部和防区在本国、
指挥官有名片且军衔出自序列、L0 与国家名片一致、集体勋章能对上勋章名片。
