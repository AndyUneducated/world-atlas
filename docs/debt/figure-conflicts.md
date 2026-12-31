# 正文里的数字、纪录和兵力：欠账已清空（M314 → M317）

`pipeline/atlas/debt.py` 的三类欠账指到这一页：`figure_in_prose`、`record_in_prose`（检查 `figures.quote_errors`、`claim_errors`）和 `strength_below_exceeds`（检查 `military.strength_errors`）。M317 把它们全部清空，`world/registry/debt.yaml` 里已经没有这三个名单；清空过的类别不能再回来，新内容出同样的错直接报错。写法和规则见 `docs/schema.md`「正文里的数字和纪录」和 `docs/military.md`「兵力」。

怎样改的（逐条的决定在 `pipeline/tools/migrations/m317_figures.yaml`，由 `m317_content.py` 套用，再跑 0 处）：

- **12 处数字**都以地图为准改成记号；同一个数在别的名片上手写着的 6 处一起改成指向那张名片的记号；尼日多尔老路的走向和路牌按画出来的线改写。瓦希拉群岛管理区的 `area_km2`（500）没有动：它参与划分地图，正文改为引用群岛的陆地面积。
- **2 处纪录**（洛米西鲁河特大桥，中英文各一）改成这条线路确实持有的纪录的记号。
- **11 处兵力**：下属之和超过上级的原因都是重复计算或另册登记，改法是在下属的记录上写 `strength_apart`（36 支；`double_counted` 的 30 支都用 `in` 写明算在哪支部队里）。改了数字的三处：美国武装部队 1,320,000 → 1,324,000；瓦尼亚第 3 山地步兵师 7,000 → 8,500、陆军 69,000 → 73,000（借给联合指挥部的旅和轮换营原来装不进去）。阿瓦拉齐马罗瓦托军区：两个集团军的三万人算在军区的三万四千人里（`in`），军区的三支直属部队按各自名片写的战时编制和平时骨干写明预备役（炮兵师 9,800 里 8,100，工兵旅 4,200 里 3,100，筑垒地域 13,000 里 12,100），于是军区自己的常备人员是 3,700，和名片上的「其余四千人」对上。

## counted_in_exceeds：算进别的部队的人，那些部队装不下（2 处，M324）

检查：`military.strength_errors`（M317 复审时加）。写了 `strength_apart: {as: double_counted, in: …}` 的部队，把人算进 `in` 点名的部队；被点名的几支部队兵力之和，要装得下它们自己的下属和所有算进来的人。案例键：被点名的部队的编号，按字母序用空格连起来。这是新检查查出的新矛盾，数字要由用户定，所以和登记这一类的代码同一次提交进名单。

| 被点名的部队 | 兵力之和 | 它们自己的下属 | 算进来的 | 差 | 建议 |
|:--|--:|--:|--:|--:|:--|
| 中国陆军、海军、空军 | 1,570,000 | 384,000 | 1,622,000（六个战区） | 436,000 | 战区的兵力合计本身就超过三个军种；战区海军、空军和军种直属的舰队、航空兵有重复的名片。M324 定：下调战区的数，或把战区下面的集团军、战区海空军改挂到军种名下 |
| 美国陆军、海军、海军陆战队、空军、太空军、海岸警卫队 | 1,323,400 | 798,200 | 861,600（十一个联合司令部） | 336,400 | 职能司令部（战略、运输、特种作战）的人同时在地区司令部和军种自己的下属里。M324 定：`in` 改写到具体的下属，或下调司令部的数 |

## 附：没有写成记号、检查也不拦的纪录说法（M314 时列出 69 处）

M314 只把和枚举说法一致的纪录换成记号；下面这些当时留作文字，原因见最后一栏。它们不算欠账（检查不报错），只是没有东西核对它们：
地图改了，这些话不会自己跟着变。「构建不核对名次」是现在的规则（`{{record:…}}` 只认第一），所以「第二大」「第三高」一类改不成记号，改动岛屿、湖泊、河流或山峰时要按这张表看一遍。

M316 把 69 处逐条对照了今天的源文件（查的是那句话还在不在，没有重新核对名次是否正确）：**38 处仍是文字**，31 处在 M314 复审那一轮已经换成记号或改掉了。
仍是文字的里面，`nat_prhp24` 两处在 M317 改成了记号（现在是 36 处）；其余的名次对不对没有核对。

| 原序号 | 名片 | 栏 | 纪录 | 原文 | 当时为什么没改 |
|--:|:--|:--|:--|:--|:--|
| 1 | div_481wnn 西尔米乌维特冰盖管理区 | `notes.en` | 最大岛屿 | the second largest island in the territory | 带名次或「之一」 |
| 5 | div_7ee7ab 卡瓦卢维特区 | `notes.en` | 最大岛屿 | the fourth largest island in the territory | 带名次或「之一」 |
| 6 | div_7ee7ab 卡瓦卢维特区 | `notes.en` | 最大岛屿 | the fourth largest island in the territory | 只有一种语言提到 |
| 9 | div_dk2gh7 基卢克图阿尔原住民自治区 | `notes.en` | 最大岛屿 | the third largest island in the territory | 带名次或「之一」 |
| 10 | div_dk2gh7 基卢克图阿尔原住民自治区 | `notes.en` | 最长河流 | the third longest river in the territory | 带名次或「之一」 |
| 11 | div_gfjesn 伊卢克帕卡区 | `notes.en` | 最大岛屿 | the third largest island in the territory and its | 带名次或「之一」 |
| 13 | div_jhtwr7 安巴拉努西 | `notes.en` | 最高峰 | the highest massif on the island | 说法和枚举不同 |
| 17 | div_t8bg0d 克拉尔瓦滕区 | `notes.zh` | 最大湖泊 | 克拉尔瓦滕湖是北维京岛最大的湖泊之一 | 带名次或「之一」 |
| 18 | div_xp7ha2 基鲁迈联合邦 | `notes.zh` | 最大岛屿 | 是主岛之外领地最大的岛屿 | 只有一种语言提到 |
| 21 | div_zq16x4 皮图库维特区 | `notes.en` | 最大岛屿 | the fifth largest island in the territory | 带名次或「之一」 |
| 22 | div_zq16x4 皮图库维特区 | `notes.en` | 最大岛屿 | the fifth largest island in the territory | 只有一种语言提到 |
| 24 | nat_2b0688 伊卢克塔克湖 | `notes.en` | 最大湖泊 | the second largest lake in the territory after Illurjuaq | 带名次或「之一」 |
| 27 | nat_3njsdv 图卡尔尤阿克岛 | `notes.en` | 最大岛屿 | the thirteenth largest island in the territory | 带名次或「之一」 |
| 29 | nat_554jpc 皮图库维特群岛 | `notes.en` | 最大岛屿 | the fifth largest island in the territory | 带名次或「之一」 |
| 30 | nat_554jpc 皮图库维特群岛 | `notes.en` | 最大岛屿 | the fifth largest island in the territory | 只有一种语言提到 |
| 31 | nat_5hdtr2 纳卢尤阿克岛 | `notes.en` | 最大岛屿 | the eighth largest island in the territory | 带名次或「之一」 |
| 33 | nat_6xq372 卡鲁克岛 | `notes.en` | 最大岛屿 | the tenth largest island in the territory | 带名次或「之一」 |
| 34 | nat_6y7y3n 乌维克萨克岛 | `notes.en` | 最大岛屿 | the ninth largest island in the territory | 带名次或「之一」 |
| 35 | nat_7fcbdm 雅尔斯托尔峰 | `notes.en` | 最高峰 | the fourth highest peak on North Viking Island | 带名次或「之一」 |
| 36 | nat_8f01h7 西尔米乌维特群岛 | `notes.en` | 最大岛屿 | the second largest island in the territory | 带名次或「之一」 |
| 37 | nat_99nd2b 基库维克岛 | `notes.en` | 最大岛屿 | the second largest island in the territory after | 带名次或「之一」 |
| 38 | nat_ac00q9 帕卡尔尤阿克岛 | `notes.en` | 最大岛屿 | the third largest island in the territory | 带名次或「之一」 |
| 41 | nat_b1fv64 皮图克尤阿克岛 | `notes.en` | 最大岛屿 | the fifth largest island in the territory | 带名次或「之一」 |
| 42 | nat_bk19x1 伊卢克帕卡群岛 | `notes.en` | 最大岛屿 | the third largest island in the territory | 带名次或「之一」 |
| 43 | nat_bzp202 尼尔赛卢湖 | `notes.en` | 最大湖泊 | the third largest lake in the territory after Illurjuaq | 带名次或「之一」 |
| 44 | nat_dppqz7 陶瓦克岛 | `notes.en` | 最大岛屿 | the seventh largest island in the territory | 带名次或「之一」 |
| 47 | nat_m8ew55 斯图登韦尔赫峰 | `notes.en` | 最高峰 | the second highest peak on Vedra and the highest point of | 带名次或「之一」 |
| 49 | nat_mgz2yw 通纳克岛 | `notes.en` | 最大岛屿 | the fourteenth largest island in the territory | 带名次或「之一」 |
| 52 | nat_pgmb4p 苏瓦西尔米冰原 | `notes.en` | 最长河流 | the second longest river in the territory | 带名次或「之一」 |
| 54 | nat_prhp24 洛米西鲁河 | `notes.en` | 最长铁路桥 | the longest railway bridge in the territory | 没有名片声明这条纪录 |
| 55 | nat_prhp24 洛米西鲁河 | `notes.zh` | 最长铁路桥 | 这是领地最长的铁路桥 | 没有名片声明这条纪录 |
| 57 | nat_r6y4ex 卡瓦卢克图克峰 | `notes.en` | 最高峰 | the third highest peak on North Viking Island | 带名次或「之一」 |
| 60 | nat_vpay49 卡瓦卢维特群岛 | `notes.en` | 最大岛屿 | the fourth largest island in the territory | 带名次或「之一」 |
| 61 | nat_vpay49 卡瓦卢维特群岛 | `notes.en` | 最大岛屿 | the fourth largest island in the territory | 只有一种语言提到 |
| 62 | nat_vv2c47 卡瓦卢格尤阿克岛 | `notes.en` | 最大岛屿 | the fourth largest island in the territory | 带名次或「之一」 |
| 63 | nat_w3c8nk 霍尔沃思峰 | `notes.en` | 最高峰 | the second highest peak on North Viking Island | 带名次或「之一」 |
| 64 | nat_x9bmeh 自由河 | `notes.en` | 最长河流 | the second-longest river on North Viking Island | 带名次或「之一」 |
| 65 | nat_y29gc8 尼尔萨河 | `notes.en` | 最长河流 | the second longest river in the territory | 带名次或「之一」 |

已经不在的 31 处（备查）：div_5yf581 `flag_notes.en`、div_5yf581 `flag_notes.en`、div_5yf581 `notes.en`、div_d48kz7 `notes.zh`、div_d48kz7 `notes.zh`、div_gzefq6 `notes.zh`、div_mzhe0m `notes.zh`、div_q5h8zp `notes.zh`、div_rdypg7 `notes.en`、div_yjghe9 `notes.en`、div_yjghe9 `notes.zh`、nat_1wpnhj `notes.zh`、nat_2ens6y `notes.zh`、nat_2ens6y `notes.zh`、nat_4jepwq `notes.zh`、nat_69pc21 `notes.en`、nat_azh3cs `notes.en`、nat_azh3cs `notes.zh`、nat_hnhpgn `notes.zh`、nat_hvjjwy `notes.zh`、nat_mfx833 `notes.en`、nat_n5s4er `notes.en`、nat_n5s4er `notes.zh`、nat_pk5atx `notes.zh`、nat_qsrakx `notes.en`、nat_t042qt `notes.en`、nat_v82cvm `notes.zh`、poi_9wff2j `notes.en`、poi_dcr3pv `notes.en`、poi_dve190 `notes.zh`、poi_fsxvms `notes.en`。
