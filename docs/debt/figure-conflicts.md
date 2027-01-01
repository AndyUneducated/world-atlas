# 正文里的数字、纪录和兵力：欠账已清空（M314 → M317，兵力的最后一类 M324）

`pipeline/atlas/debt.py` 的三类欠账指到这一页：`figure_in_prose`、`record_in_prose`（检查 `figures.quote_errors`、`claim_errors`）和 `strength_below_exceeds`（检查 `military.strength_errors`）。M317 把它们全部清空，`world/registry/debt.yaml` 里已经没有这三个名单；清空过的类别不能再回来，新内容出同样的错直接报错。写法和规则见 `docs/schema.md`「正文里的数字和纪录」和 `docs/military.md`「兵力」。

怎样改的（逐条的决定在 `pipeline/tools/migrations/m317_figures.yaml`，由 `m317_content.py` 套用，再跑 0 处）：

- **12 处数字**都以地图为准改成记号；同一个数在别的名片上手写着的 6 处一起改成指向那张名片的记号；尼日多尔老路的走向和路牌按画出来的线改写。瓦希拉群岛管理区的 `area_km2`（500）没有动：它参与划分地图，正文改为引用群岛的陆地面积。
- **2 处纪录**（洛米西鲁河特大桥，中英文各一）改成这条线路确实持有的纪录的记号。
- **11 处兵力**：下属之和超过上级的原因都是重复计算或另册登记，改法是在下属的记录上写 `strength_apart`（36 支；`double_counted` 的 30 支都用 `in` 写明算在哪支部队里）。改了数字的三处：美国武装部队 1,320,000 → 1,324,000；瓦尼亚第 3 山地步兵师 7,000 → 8,500、陆军 69,000 → 73,000（借给联合指挥部的旅和轮换营原来装不进去）。阿瓦拉齐马罗瓦托军区：两个集团军的三万人算在军区的三万四千人里（`in`），军区的三支直属部队按各自名片写的战时编制和平时骨干写明预备役（炮兵师 9,800 里 8,100，工兵旅 4,200 里 3,100，筑垒地域 13,000 里 12,100），于是军区自己的常备人员是 3,700，和名片上的「其余四千人」对上。

## counted_in_exceeds：算进别的部队的人，那些部队装不下（2 处，M324 清空）

检查：`military.strength_errors`（M317 复审时加）。当时战区和联合司令部写 `strength_apart: {as: double_counted, in: 各军种}`，检查要求被点名的军种装得下「自己名下的单位」加「所有算进来的人」，中国差 436,000，美国差 336,400。

M324 的改法（数在 `pipeline/tools/migrations/m324_ranks.yaml` 的 `commands`、`strengths`、`apart`、`fields`）：

- 指挥机关的原因改叫 `under_command`（只有类型标了 `commands` 的部队能写，[military.md](../military.md)「兵力」），**合计的规矩没有放宽**：军种的人要么在军种自己名下的单位里，要么在指挥机关名下的单位里，两边加在一起不超过军种的兵力（按单位的 `branch` 分军种算），各军种合计也一样。
- 超出的部分靠下调指挥机关一边的数解决，没有增加任何兵力；确实是同一批人的两处，在单位自己的记录上写明。

**中国**（陆海空三军 1,570,000 不变）：

| 改了什么 | 原来 | 现在 |
|:--|--:|--:|
| 六个战区合计 | 1,622,000 | 1,244,000（东部 277,000、南部 235,000、西部 180,000、北部 259,000、中部 245,000、领地 48,000） |
| 五个战区陆军机关合计 | 97,000 | 70,000（陆军名下的两个军区 130,000 加各战区的陆军单位，原来比陆军的 870,000 多 27,000） |
| 三个战区海军和长夏舰队合计 | 232,000 | 145,000（它们的 12 个基地和支队同比例下调） |
| 海军航空兵、潜艇部队 | 全部算在海军自己名下 | 写明其中 46,000 人（舰载和无人航空兵）、13,000 人（无人潜航器部队）驻在各战区海军的基地、已计入基地的数（`double_counted`） |

海军原来的问题最大：自己名下的陆战队、航空兵、潜艇部队 214,000，加上战区海军 232,000，是海军 300,000 的一倍半。现在是 155,000 加 145,000。

**美国**（六个军种 1,323,400 不变）：

| 改了什么 | 原来 | 现在 |
|:--|--:|--:|
| 十一个联合司令部合计 | 861,600 | 494,600（印太 160,000、战略 84,000、运输 86,000、特种作战 70,000、欧洲 50,000、中央 27,000、网络 10,000，其余四个不变） |
| 各司令部名下的海军单位 | 351,600 | 198,000（太平洋舰队 124,000、海运司令部 30,000、第 144 特混舰队 20,000、第 6 舰队 13,000、第 5 舰队 10,400，下属同比例下调；第 3、第 7 舰队写明舰艇和飞机属于太平洋舰队的三个类型司令部） |
| 各司令部名下的空军单位 | 108,000 | 58,000（全球打击司令部 44,000、驻欧空军 14,000） |
| 陆军太空与导弹防御司令部的军种 | 太空军 | 陆军（它是陆军的司令部，原来的写法让太空军多出 6,780 人） |
| 特种作战司令部的类型 | 特种部队 | 司令部（指挥机关才能写 `under_command`） |

这些数因此离现实更远（印太司令部 16 万、太平洋舰队 12.4 万），是「名片上的数要加得起来」和「不新增兵力」两条一起的结果；要换成别的平衡（例如下调军种自己名下的单位，或把海军的总数调高、空军调低），由用户定。

## 附：没有写成记号、检查也不拦的纪录说法（M314 时列出 69 处）

M314 只把和枚举说法一致的纪录换成记号；下面这些当时留作文字，原因见最后一栏。它们不算欠账（检查不报错），只是没有东西核对它们：
地图改了，这些话不会自己跟着变。「构建不核对名次」是现在的规则（`{{record:…}}` 只认第一），所以「第二大」「第三高」一类改不成记号，改动岛屿、湖泊、河流或山峰时要按这张表看一遍。

M316 把 69 处逐条对照了今天的源文件（查的是那句话还在不在，没有重新核对名次是否正确）：**38 处仍是文字**，31 处在 M314 复审那一轮已经换成记号或改掉了。
仍是文字的里面，`nat_prhp24` 两处在 M317 改成了记号（现在是 36 处）；其余的名次 M322（2027-01-01）由一名独立核对者逐条对了 `world/registry/linux-build.json` 里量得的数字：36 处全部属实，没有改动。最弱的一条是第 13 处（马罗卡山是拉诺瓦最高的山体）：别的山脉的高度由构建填入，核对者只对了名片正文里写明的高度和两座火山的记录。另可把克拉尔瓦特恩湖的「最大的湖泊之一」改成纪录记号（它就是最大的），没有做。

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
