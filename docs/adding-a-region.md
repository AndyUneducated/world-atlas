# 新增一个地区

从零到上线的完整步骤。每一步写明改哪个文件、跑哪条命令、多久能知道对错。
原则：**先用几秒钟的检查把错误找出来，再跑几分钟的构建**。

| 命令 | 用途 | 耗时 |
|:--|:--|:--|
| `python pipeline/build.py --check` | 源数据的全部检查（区划、路线、地物、地点、政治、登记表、文件归档……）；不需要构建过，新克隆、新地区都能跑 | 约 5 秒 |
| `python pipeline/build.py --lint` | 把名片阶段空跑一遍，列出构建会停下的全部问题和只拦发布的问题（过期的图片、欠账）；不写任何文件。**它在上一次构建的地图上检查**：源文件里有地图还没有的名片（新地点、新线路、新区划，或从没构建过）时只说一句「先跑 `python pipeline/build.py`」就停下 | 约 20 秒 |
| `python pipeline/build.py --only <地区>` | 只重建这一个地区，其余取缓存 | 1–4 分钟 |
| `python pipeline/build.py --text` | 地图没变、只改了名片文字、部队、人物、勋章、冲突时，只重做名片；地图用到的东西变了就停下并说明是哪一项 | 约 25 秒 |
| `python pipeline/verify.py [--only 关键词] [--all]` | 对构建结果做全部检查 | 约 1 分钟 |

名片正文里凡是构建量出来的数（长度、面积、海拔、最长的桥隧）和纪录都写记号，由构建填入（M314，写法见 [schema.md](schema.md)「正文里的数字和纪录」），
所以不必照某一台机器的构建结果抄数字；macOS 和 Linux 的构建各自填各自量出的数，线上以 CI（Linux）为准。

## 0. 起名和骨架

地区名是所有文件共用的短名（小写，如 `vedra`）。文件靠前缀 `<地区>-` 归到地区名下，所以新地区名不能是已有地区名的前缀，反过来也不行。

```sh
python pipeline/new_region.py <地区> --zh 岛名 --en "Island Name" --lonlat <经度> <纬度> --like <已有地区>
```

它会：分配岛屿根地物的编号，按中心点算出网格区和陆块码（`ref_owner`，见 [codes.md](codes.md)），
写出 `world/generator/<地区>.yaml`（框架、占位陆地、从 `--like` 地区抄来的通用参数）、
`world/features/<地区>-natural.yaml`（岛屿名片）、`world/divisions/<地区>.yaml`（空）、
`docs/regions/<地区>-design.md`（设计稿骨架），并在 `world/climate.yaml` 加一条气候设置。
已有文件不会被覆盖；加 `--dry-run` 只看不写。

骨架写完以后 `python pipeline/build.py --check` 会报「这个地区还没有国家或城市，不能构建」：这是对的，第 5 步写出国家和城市它就过了。
在那之前所有构建命令都会停在这一条上（包括别的地区的构建），所以新地区的骨架要么一口气做到第 5 步，要么先放在分支上。

新地区一律用「维德拉模式」：根是岛屿自然地物，岛上各国平等（拉诺瓦以一个国家区划为根，是历史做法，不要再用）。

## 1. 设计稿

先写 `docs/regions/<地区>-design.md`：位置和大小、国家列表（政体、人口、面积、语言）、地形气候、语言与命名、冲突关系。
**用户同意后再写数据。**

## 2. 新语言（如果有）

新语言要在这些地方登记，漏一处就会报错：

| 位置 | 内容 |
|:--|:--|
| `schema/enums.json` `name_lang` | 语言标签、中英文名称和名片上的缩写（`tag`）；加完跑 `npm run gen`。管线的 `NAME_LANGS` 和网站的类型、名称表都从这里来（M313） |
| `pipeline/atlas/world.py` `NATIVE_LANGS` | 可作本国语言的标签 |
| `pipeline/atlas/pools.py` `LANGS` | 姓名库语言 |
| `pipeline/atlas/politics.py` 语言显示名 | 中英文名称 |
| `pipeline/import_csv.py` 列名 | 仅用 CSV 导入时需要 |
| `world/economy.yaml` `languages_more` | **加在末尾**，顺序变了会改动其他地区的数字 |
| `world/names/streets.yaml` `<语言>_words` | 街道用词 |

注意：`world.py`（加载）是地区构建会用到的代码，改它会让所有地区重建一次（约 4 分钟）；`worldcheck.py`（源文件的检查）不是，改它不重建地区。

## 3. 国旗

每个国家的旗帜画在 `src/lib/nationFlags.tsx`，设计记录写进 `world/registry/flags/`，
配色制度在 `flag-system.yaml`。没有旗帜的国家过不了 `--check`。

```sh
python pipeline/flagcheck.py [id …]          # 十项旗帜检查，不需要构建
python pipeline/flagpreview.py <分组>          # 生成设计记录预览，flags.html?c=records&f=<分组>
```

## 4. 地理

1. `world/generator/<地区>.yaml`：把占位陆地换成真正的海岸（`land.outlines` / `land.lobes`）、山脉（`terrain.ridges`）、
   湖泊与河流（`hydrology`）。坐标是「设计公里」，原点在框架西南角，乘 `frame.scale` 得实际公里。
2. **先做第 5 步里构建所需的最少内容**：至少一个国家和它的城市（`world/divisions/<地区>.yaml`）、生成器的 `states:` 和 `layout.cities`，并且 `--check` 通过（各登记表的条目）。没有国家或城市的地区不能构建。
   然后 `python pipeline/build.py --only <地区>`，读 `.cache/candidates-<根编号>.json`：构建识别出的河流、山峰、海湾、海角、岛屿。
   `--only` 只重建这一个地区；别的地区如果也过期了，这次的地图就不算今天的，下一次不带参数的 `python pipeline/build.py` 会把它们补上（`--text` 在那之前会拒绝）。
   这一次构建之后 `--lint` 才能用（它在构建出的地图上检查名片）。
3. 在 `world/features/<地区>-natural.yaml`（也可以分成 `-rivers`、`-relief`、`-coast`）给它们起名，用 `detect: { kind, at_km }` 对上候选。
4. 名片里说「属某区」的岛屿，若分区把它划给了别人，在生成器 `layout.islands` 里写一个岛上的点认领。

## 5. 国家和城市

`world/divisions/<地区>.yaml`，手写。照抄 `world/divisions/vedra.yaml` 里一个国家的全部字段：
`codes`（三字母码、网格区、数字码）、`population`、`area_km2`、`capital`、`color`、`flag`、`traits`、`nation`。
编号用 `python pipeline/new_id.py div N`。然后：

- 生成器 `states:` 列出各国（或大国的一级单位），`layout.cities` 给每个单位一个锚点，`layout.districts` 给每个城市一个偏移。
- 每个国家还要登记到下表各处。除最后一行外，**`--check` 或 `--lint` 会逐条指出漏了哪个**：

| 文件 | 内容 | 漏了会怎样 |
|:--|:--|:--|
| `world/economy.yaml` `base_gdp_per_capita` | 人均产值基数 | `--check` 直接报错 |
| `world/people/honours.yaml` `states` | 称号和授勋规则 | 人物名片无规则可查 |
| `world/people/looks.yaml` | 肖像的相貌、服饰、背景 | 肖像没有本国特征 |
| 国家记录的 `nation.regime`（自治的领地写自己的 `regime`）和 `founded`（M318） | 体制家族（人物履历的比例带按它定，`world/people/careers.yaml`）；本国成立的年份（任职和履历条目不能早于它） | `--check` 报错 |
| `world/politics.yaml` 每个政党的 `founded`（M318） | 政党成立的年份 | `--check` 报错 |
| `world/people/careers.yaml` `conditions.war_torn.states` | 本土打过仗、有人流离失所的国家（必须是某张冲突名片的一方） | 流亡的比例按平时的带算 |
| `world/names/profiles.yaml` `states` | 姓名构成 | 无法给人物起名 |
| `world/registry/plates.yaml` `states` | 车牌 | 没有车牌 |
| `world/registry/insignia.yaml` | 徽标传统（可省，有 `_default`） | 用默认式样 |

第一次构建后，对照地图把名片里的方位、相邻关系改对。

## 6. 政府建筑、地点、交通

- 政府建筑：`world/registry/facilities.yaml` 的清单，地点写在 `world/places/<地区>-places.yaml`。
- 批量加地点：`npm run data:add`（模板 `templates/batch/places.yaml`）；`npm run data:place` 不用构建就能检查位置、列出空位。两者都需要先有一次构建。
- 交通：`world/transport/<地区>-roads.yaml`、`<地区>-rail.yaml`。
- verify 的「与其他岛屿对等」检查要求每国至少 20 个地点、5 条干线公路、3 条铁路、4 条二级公路、10 个组织。
- 地点必须落在它登记的区划（`in`）里；写「在某县」的名片，位置就得在那个县。verify 会查出放错 2 公里以上的。

## 7. 政治

`world/politics.yaml`（议会、内阁、政党及其立场和法律地位、组织）、`world/party-structure/<地区>.yaml`。

## 8. 姓名库

`world/names/pools/<语言>-N.yaml`，规则见 [names.md](names.md)。

```sh
python pipeline/tools/pools.py check
```

## 9. 区县（可选）

`world/divisions/<地区>-wards.yaml`，生成器 `layout.wards` 给每个区县一个种子点，或者一串点：第一个是种子，
后面是名片文字说在本区的地点，划界时会尽量把它们划进来（M275，`pipeline/atlas/wards.py`）。坐标从城镇中心算起，
以城市的等效半径为单位（东、北为正）。需要重建该地区。

名片正文的长度、语气和内容按 [writing.md](writing.md)（各种名片都适用）。
每个区县的名片要和别处一样满（verify 的「cards of a level are equally full」）：两段文字，合计 280 字以上，点名区内的
地点时用 `[[编号]]`，编号必须是一张存在的名片（M312：`build.py --lint` 和 verify 都会拦下指向不存在名片的链接；
街道的编号随地区重建而变，重建后写了街道链接的名片要重跑 `--lint`，街道没了就改成用文字说）；行业写在 `traits`，经济、人口、气候和选举由构建算出，各区相加等于所在的市。地点搬家或改划区县以后，
跑 `python pipeline/placecheck.py` 看有没有压在一起。

## 10. 武装力量

`world/military/<词干>-<序号>.yaml`，规则见 [military.md](military.md)。词干是这个国家的文件名前缀，登记在 `world/registry/files.yaml`（一般用英文国名的短横线写法，定下后不再改），人物名片也用它。编号 `python pipeline/new_id.py mil N`。
军事强国（L2 部队满 1,000 人就要写到 L3）写在国家自己的记录上：`traits.military_power: true`（M315，代码里不再有名单）。
起步用脚手架：先在国家记录的 `nation` 里写好 `regime`（M324），再跑 `python pipeline/new_region.py forces <国家编号> --stem <词干> --zh 某国国防军 --en "…" --strength <正规兵力>`。它登记词干并写出 `world/military/<词干>-1.yaml`，里面是按新结构写好的三条记录（武装力量整体、一个写明 `branch` 的军种、一个写明 `arms` 和 `number` 的旅），编号已取好，文字是 TODO；武装力量整体带着给定的兵力、`regular: true` 和一张军衔序列，序列写到这个兵力所在那一档允许的最高一级，将官级带 `grade`，注释里写明本档的最高军衔和将官人数范围（`world/registry/rank-bands.yaml`）。以后加的部队写进 `python pipeline/new_card.py force <国家编号> [支数]` 给出的文件。
部队是什么写成字段（M314，`military.md`「军种、兵种、编制、番号」）：军种 `branch`（每个军种必写，树顶的部队类型给不出军种的也必写）、兵种 `arms`、
编制 `echelon`、番号 `number`、联盟部队的 `union`；名字不当数据读，只和字段核对。徽标的国家传统写在 `world/registry/insignia.yaml`（键是国家或联盟的编号，
色带按军种、图案按兵种，不写名字的正则）；番号不连排的国家或有空号的，写 `world/registry/numbering.yaml`。
写完跑 `python pipeline/build.py --lint`。

## 11. 人物和肖像

人物名片的职务（`posts`）每条都写所在机构的编号（`body`），`people.py brief` 给出的每个职位的 `at` 就是它；写法见 `docs/people-research.md`。
国家、政党、部队名片点名的每个人，`people.py lint` 和 `build.py --lint` 都按编号核对本人名片上有没有这一条，没有就不通过。

履历（`career`，M318）是一条一条的记录：每条写 `kind`，任职写条线、层级、与上一任的关系、所在机构，晋衔写 `rank`，在国外写 `abroad`，战争用链接。新写的名片必须逐条标明（不标明的会让「未标明」的人数超过钉的数，`--check` 不通过），并通过二十条规则；一国的人写完以后，各项比例要落在它的体制的带里。规则和写法见 [people-research.md](people-research.md) 第六节「履历」。成批写的时候：

```sh
python pipeline/tools/people.py quota <国家编号> scratch/quota A=<文件>,<文件> B=<文件>   # 每个写手每项指标要有几个人：一国的写手一次算完，写进 scratch/quota/A.json …
python pipeline/tools/people.py pack <文件…>                                    # 写的人要读的材料
python pipeline/tools/people.py brief-careers <国家编号> <文件…> --quota scratch/quota/A.json --base <动笔前的提交>   # 填好的任务书（pipeline/tools/briefs/careers.md）
python pipeline/tools/people.py careers <文件…> --quota scratch/quota/A.json --base <动笔前的提交>   # 自查（含「除 career 以外什么都没改」），最后一行必须是 0 problems
```

```sh
python pipeline/tools/people.py freeze                 # 把构建里抽到名字的官员登记进 registry.yaml
python pipeline/tools/people.py brief <国家编号>         # 该国要写名片的人、职务、地点、政党（给写名片的人看）
python pipeline/new_id.py per N                        # 手写人物的编号
python pipeline/tools/people.py register per_… 中文名 "English Name" …
python pipeline/new_card.py person <国家编号> N         # 这 N 张名片写进哪个文件（满了就建下一个；没有部队的国家用 --stem 登记词干）
python pipeline/tools/people.py lint world/people/cards/<词干>-<序号>.yaml      # 名片的形状、职务、荣誉、党籍，和履历的全部规则
python pipeline/tools/portraits.py make --state <国家编号>     # 本机画图，约 20 秒一张
python pipeline/tools/likeness.py --state <国家编号> --bump    # 找出同国太像的肖像并排进重画
python pipeline/tools/portraits.py make <要重画的编号 …>
```

名片写在 `world/people/cards/<词干>-<序号>.yaml`，由每张名片的 `state` 决定，一个文件最多 120 张，归档后不再搬动；规则见 [people-research.md](people-research.md) 第六节。
同一国家里男女、年龄、相貌要有差别；照片里的性别必须和名字一致。

画图工具（肖像、勋章、油画、标志）每画一张就在 `world/registry/pictures/` 写一条配方（M316），图和配方一起提交；缺配方的图 `--lint` 不通过。
图画好以后又改名片的，`--lint` 会报过期：`make <编号>` 重画，或 `pictures.py accept` 写明理由（[people-research.md](people-research.md) 五）。所以先把名片定稿再画图。

## 12. 勋章

`world/people/orders/<国家>.yaml`，每条写颁授者 `issuer:`（国家、领地、省或联盟的编号；M312 起不再叫 `state`），然后 `python pipeline/tools/medals.py make`。
分级的勋章每一级写 `{key, zh, en}`（M314）：`key` 是小写英文加下划线（`first_class`、`grand_cross`），人物和部队的荣誉记录用它指明等级，改了 `key` 要同时改持有者的记录（`--lint` 会报）。
可选的几项：`ungraded: {zh, en, holders: own | own_units | any}`（不带等级也是一种持有方式时，这种持有叫什么、谁可以这样持有：`own` 是颁授者自己的人和部队，`own_units` 只限颁授者自己的部队（集体授予部队而不分级的勋章写这个，本国的人物漏写等级仍然报错），`any` 是任何人；不写就表示必须带等级）、`award_years: [年份…]`（只在固定的场合颁发的纪念章、周年章：列出每一次颁发的年份，持有者记录里出现别的年份构建不通过；不写就表示设立以后任何一年都可以授）、`grade_style`（`in`：英文写 in Gold；`device`：等级是奖章发下来以后再加的饰条或缀饰，持有者写 `grade_years`）、`inscribed: true`（每一件有自己的题字）、`abroad: {zh, en}`（在外国人名片上的名称，里面要包含勋章自己的名称；第一次有外国人获授时写，没写构建会报）。

## 13. 冲突

`world/conflicts.yaml`，要和各国名片的 `nation.wars` 两边对上。编号 `python pipeline/new_id.py cfl`。
然后 `python pipeline/tools/paintings.py make`。

## 14. 收尾

```sh
python pipeline/build.py && python pipeline/verify.py && npm run test:site && python pipeline/tiles.py   # 即 npm run data
npm run data:linux        # 容器里做 Linux 构建，把这次构建的记录写进 world/registry/linux-build.json（docs/platforms.md；约 20 分钟）
python pipeline/build.py --lint   # 正文或字段提到的生成名片（街道、车站）必须是 Linux 构建里有的；不在记录里的会列出来
npx tsc -b && npm run dev # 浏览器里看一遍
```

上线的构建以 CI（Linux）为准（[platforms.md](platforms.md)）：新地区生成的街道、车站记在 `world/registry/linux-build.json`，和代码、数据一起提交。没有先做 `data:linux` 就推送，CI 会在核对记录的一步失败并提示 `python pipeline/tools/machines.py pull`，取回记录、改掉失效的链接后再提交。

更新 `README.md`（地区列表、数字）、`DECISIONS.md`、`ROADMAP.md`、`docs/regions/<地区>.md`，推送；CI 会再构建、校验、部署一遍。

## 先后次序（伊尔马拉岛的教训）

顺序错了要返工，按这个次序省时间：

1. **地形先定死，再写依赖它的文字。** 海岸、湖泊、城市位置和区县种子点没定稿以前，名片里不要写「临海」「湖边」「某某以北多少公里」；
   写了就要在改动地形以后逐条核对（区县边界里是否真有那片水）。
2. **地点先写内容，后落位。** 名片可以和地形同时写；经纬度、偏移和朝向等地形定稿后用脚本一次摆好，再跑 `placecheck.py`。
   地形每动一次，落位就要重来一次。
3. **关键事实先列成一张表**：在位年份、历任要职、入盟和立国日期、党首、番号、旗舰名。多人分头写名片时，
   每人都照这张表；写完再用脚本查同一职务有没有两个人、同一数字有没有两种说法。
4. **线路先定走向，再写名片**：长度、最长的桥隧和防雪棚（名字和长度）、跨河次数不手写，写记号由构建填入：
   `全长约 {{stats.length_km~10}} 公里`、`{{structures.bridge.names}}长约 {{structures.bridge.km~1}} 公里`；岛屿、河流、山峰同理（`{{stats.area_km2_mapped~100}}`、`{{stats.elevation_m}}`）。
   「世界最长的……」「领地最高峰」是纪录：名片写 `records: [{record, scope}]`，正文写 `{{record:longest_bridge@world}}`（范围的词由记号写出），别的名片提到它写 `{{rte_….record:longest_bridge@world}}`，构建核对它成立。
   新地区的生成器文件要写 `called`（正文怎样称呼这个地区：`word: {zh: 全岛, en: on the island}` 等，`new_region.py` 已生成），部队兵力在正文里写 `{{force.strength}}`。
   手写这些数或纪录，`--lint` 和构建会报错（[schema.md](schema.md)「正文里的数字和纪录」）。途经的地方仍以构建结果为准。
5. **肖像排在最后，但要早开始**：一张约 26 秒，一千张要七个多小时，一次只能画一队。人物名片一写完就可以排队，不必等地图建好。
   几批接着画时，把编号合成一个清单交给一条命令；不要用 `pgrep -f 脚本名` 等前一批，等待的命令自己也会被它找到。
   先画二三十张，拿名片对照肤色、发色、性别、军帽，没问题再画其余的；移民多的国家要在 `looks.yaml` 写 `base`（见 [people-research.md](people-research.md) 五）。
6. **画框四周留够海**：海岸离画框边缘至少留 30 个设计单位，以后要加小岛或延长海角才有地方；框架上线以后不能改。
7. **手写的车站写进铁路的 `via`**（写地点编号，不写城市编号），不然同一座城会有两座车站。
8. **新的类型只在一处登记**（M313）：给部队、勋章、组织、地点、语言等加一种新类型时，在 `schema/enums.json` 对应的枚举里加一行，
   写中英文名称；名片的类型还要有图标和探索栏分组（或写 `null` 表示不列）。然后 `npm run gen`。管线的名单、网站的名称表和图标都从这一行来；
   漏了名称或图标 `build.py --check` 报错，没重新生成 `npm run build` 和 CI 报错。探索栏里按类型分小组的（自然地物、组织）同一行还要写英文复数 `many`，`npm run test:site` 会查。
   新字段、新的一种名片怎么加见 [schema.md](schema.md)。
9. **新地区不用为「所属」「颜色」「徽标」写任何东西**（M312）：每张名片属于哪个国家或领地（`state`）由构建按位置或名片点名的机构算出，
   颜色和徽标由网站的读取层按规则读（`docs/engineering.md`「读取层」）。只有新增一种名片（新的 `kind`）时，要在它的定义 `schema/kinds/<kind>.json` 里写 `belongs`（怎样归属）。
   人物列表里的小头像（`public/portraits/thumb/`）由构建从肖像生成，不入库，不用手工做。
   一级单位（领地、省、自治区……）写 `unit_type`（它是哪一种，`schema/enums.json` 的 `unit_type`）：名片的类型、首府、区花省花的叫法都从这一种来，不再各写一份文字；`--check` 会查。
   岛上跨城的公路和山河归哪一国由构建按形状算；占比正好落在细屑界线附近的，构建会报错，要把线或边界挪开一点。
   国名的全称和简称要对得上（M323，`docs/schema.md`「全称和简称」）：中英文全称的政体词、修饰词和地形词一一对应（词表是 `schema/card.json` 的 `generic_name_words.terms`，新词加进去；地名里含有表中词的国家要写简称），简称由全称的字词构成；`--check` 不通过会指出是哪个国家、读出了哪些词。
10. **国家和地区的特性写在它自己的记录上**（M315，`docs/schema.md`「国家和地区的特性」有完整的表；缺了 `build.py --check` 报错并指出是哪个国家、哪一项）。新地区要写的：
   - 每个国家（和不在地图上的国家的每块领地）：`road_system`（它怎样称呼各级公路：`trunk` 干线 / 次级，`tiered` 国家 / 领地 / 市，`state` 州 / 市（加州）；新的叫法在 `schema/enums.json` 的 `road_system` 加一行）。
   - 生成器的 `streets.nation_naming` 点了名的国家：`street_names: {people: <语言>, words: <语言>}`（街名用谁的人名库、用哪种语言的地名词根）。
   - 每个国家的 `traits.military_power: true` 或 `false`（必写）。有部队的国家在 `nation` 里写 `regime`（体制家族）；每支没有上级的部队写 `regular`，`nation.military.active` 等于写 `true` 的部队兵力之和；军衔序列里相当于将官的每一级写 `grade`（自有称号也写）：将官人数和最高军衔按 `world/registry/rank-bands.yaml` 核对（M324，[military.md](military.md)「将官和兵力」），`build.py --check` 不过会指出是哪个国家、差在哪里。五千人以上的国家要有将官的人物名片才过得了。国家名片的 `nation.military.forces` 只写部队名字，军种由构建从部队名片取。公路编号不连排的（沿用现实编号、军用代号）：`world/registry/numbering.yaml` 该国的 `roads`。
   - 以国家为键的几张表各加一条：`world/people/honours.yaml`（`pomp`、`cult` 都写）、`world/people/looks.yaml`、`world/names/profiles.yaml`（`langs` 必写；有西语的写 `double_surname`）、`world/registry/plates.yaml`、`world/registry/flag-system.yaml`。
   - 新语言：`schema/enums.json` 的 `name_lang` 加一个值，`world/names/languages.yaml` 加一行，每一项都写（车站、货运站、地铁线的叫法，街名的拼法，人名的组成和规则；没有的写 `null`）。城市名后面带着本地区土地的名字的，在生成器写 `city_endings`。
   - 有人写 `rank_standing: enlisted` 的国家，在武装力量的记录上写 `enlisted_ranks`（士官级的叫法）。
   - 地区的根是一个不控制土地的国家（声称全岛的流亡政府）时，生成器写 `island_names`；根是岛或领地时不写，土地的名字就是根名片的名字。
   - **代码里不许出现任何国家、领地、阵营、地区的编号、名字（任何语言、任何大小写、词干和变形）和代码**（`pipeline/`、`src/`、`scripts/`，连 JSON、正则和文件名；`build.py --check` 用数据里的名字逐个查）。给新国家画的旗以国名命名时，在 `scripts/state-names.json` 登记这个文件里出现的次数。新国家要有不一样的行为，就给它的记录加一项特性、在 `schema/` 里定义、在 `pipeline/atlas/traits.py` 和 `src/lib/read/region.ts` 里读。
11. **事实写成字段**（M314，旧写法 `--check` 会拒绝）：人物和部队的荣誉每条是一条记录（`order` 勋章编号或 `name`、`grade` 等级的 key、`years`），句子由构建写出；
   勋章记录的每个等级写 `key`，有外国人获授的勋章写 `abroad`（在国外的名称）；人物的 `party` 一栏链接了政党，就写 `member_of`（哪些是本人所属的；`[]` 时再写 `independent: true` 或 `other_party`）。写法见 `docs/people-research.md` 第六节。
   部队的军种、兵种、编制、番号、是否联盟部队是字段（`branch`、`arms`、`echelon`、`number`、`union`，见 `military.md`），名字里写了番号而没写 `number`、军种没写 `branch`，`--lint` 不通过；
   正文里引用本名片字段的数字和纪录写记号（`{{stats.length_km}}`、`{{record:…}}`，见 `schema.md`「正文里的数字和纪录」）。
   暂时改不了的内容矛盾只有一种留法：逐条写进 `world/registry/debt.yaml`（`pipeline/atlas/debt.py`），新内容不得往里加。
11. **一个概念一种写法**（M313，旧写法 `--check` 会拒绝）：谁担任职务一律写 `{title, name}`（政党的 `leader`、组织和企业的 `head`、企业的 `chief`、部队的 `commander`）；
   `hq` 是大楼或基地（地点），`hq_in` 是所在的行政区；不参加选举的政党写 `state: <国家>`（不再写 `seated` / `based`）；
   `capital` 只写地图上的城市编号；地点的固定位置写 `at_km`；阵营的盟主写 `leader_nation`。见 [schema.md](schema.md)。

## 联盟式的地区

几个国家组成的紧密联盟写在 `world/registry/blocs.yaml`：阵营条目加一个 `nation:` 块，名片就有和国家一样的栏目
（政府、人口、经济、军事、象征），例如 `bloc:ilmara`。联盟部队仍挂在司令部所在国名下，树顶的那一支写 `union: bloc:<名>`（M314；不再靠名字以联盟名开头来认），徽标用登记表里联盟自己的传统，番号全联盟连续；
统一的车牌写在 `world/registry/plates.yaml` 的 `bloc:<名>` 条目里，成员国不用各写一份。

## 哪些改动会让所有地区重建

地区的缓存只认两样东西：它自己的源数据，和它真正会运行的代码（`region.py` 及其引用的模块，
`pipeline/atlas/cache.py` 的 `region_modules()` 自动算出）。所以：

- 改 `economy / politics / people / military / insignia / orders / conflicts / lint` 等合并后才运行的代码，或源文件的检查（`worldcheck.py`）：**不重建任何地区**。
- 改 `world.py`、`common.py`、`region.py`、`divisions.py`、`city.py`、`streets.py` 等：全部重建。
- 升级 numpy、scipy、shapely：全部重建（版本号在缓存键里，`pipeline/requirements.txt` 已固定版本）。
