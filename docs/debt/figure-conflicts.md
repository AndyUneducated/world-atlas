# 正文里的数字和纪录：留给作者的欠账

M314 → M317。检查在 `pipeline/atlas/figures.py`（`quote_errors`、`claim_errors`），欠账名单是 `world/registry/debt.yaml` 的
`figure_in_prose`（12 条）和 `record_in_prose`（2 条），写法和规则见 `docs/schema.md`「正文里的数字和纪录」。
改好一条：把正文里的数换成记号（或改掉那句话），从名单划掉，把 `world/registry/debt-ceiling.yaml` 里的数减一；不划构建不过。

## figure_in_prose：正文手写的数和构建的数差 15% 以上（12 条）

M314 把正文里引用本名片字段的数换成了记号：和字段一致的显示不变，相差 15% 以内的改成构建的数。下面 12 处差得更多，
更像是写的时候设想的范围和画出来的不一样，正文其余部分是否成立要作者看，所以原数字没动。一条是一张名片的一个字段
（中文、英文里同一个数算一条）。构建的数是 macOS 构建的，Linux 上只差末位。

| 名片 | 字段 | 正文 | 构建 | 相差 | 建议 |
|:--|:--|--:|--:|--:|:--|
| nat_5waqej 皮卢尼岛 | 面积 `stats.area_km2_mapped` | 2900 km² | 2147.7 | 35% | 以地图为准，写 `{{stats.area_km2_mapped~100}}`；岛上「不通公路」等描述不受影响 |
| nat_e7syqw 瓦希拉岛 | 面积 | 250 | 190.7 | 31% | 瓦希拉群岛的三岛一湾画得都比写的小 20%–45%，像是整组轮廓缩小过。先定：是把群岛画大（改生成器），还是按地图改四张名片的数；改名片的话四处都写记号 |
| nat_zhnfs6 塔鲁卡岛 | 面积 | 140 | 80.1 | 75% | 同上 |
| nat_z1x5j4 赫维拉岛 | 面积 | 130 | 78.1 | 66% | 同上 |
| nat_4z65yt 瓦希拉群岛 | 总面积 | 520 | 348.9 | 49% | 同上（群岛的面积是三岛之和，跟着改） |
| nat_9fy0x5 瓦希拉湾 | 面积 | 450 | 377.0 | 19% | 同上 |
| nat_y6cx46 里巴尔纳岛 | 面积 | 1520 | 1314.4 | 16% | 以地图为准，写 `{{stats.area_km2_mapped~10}}` |
| nat_7mhm8e 皮图克马苏克海峡 | 宽 `stats.width_km` | 5 km | 4.2 | 19% | 写 `{{stats.width_km~1}}`（显示 4）；另有几张岛屿、群岛名片也写它「宽约 5 公里」，一起改成 `{{nat_7mhm8e.stats.width_km~1}}` |
| rte_nswmxp 西南海岸公路 | 全长 `stats.length_km` | 760 km | 657.6 | 16% | 正文像是设计长度。以地图为准写 `{{stats.length_km~10}}`，或核对走向是否少画了一段 |
| rte_q4mx9d 落叶松公路 | 全长 | 110 | 94.6 | 16% | 同上 |
| rte_k2rt8b 运河公路 | 全长 | 120 | 102.5 | 17% | 同上 |
| rte_t5pa1n 尼日多尔老路 | 全长 | 40 | 58.9 | 32% | 画出来比写的长 47%：多半是走向绕远了，先看线路再定 |

## record_in_prose：用文字声称、构建里不成立的纪录（1 处，中英文各一条）

| 名片 | 正文 | 构建 | 建议 |
|:--|:--|:--|:--|
| nat_prhp24 洛米西鲁河 | 说瓦洛高速铁路的洛米西鲁河特大桥（约 75 km）是「领地最长的铁路桥」/ the longest railway bridge in the territory | 长夏群岛领地最长的铁路桥是乌诺维拉真空磁悬浮重载铁路的霍拉坦特大桥（121.4 km） | 这句话不成立。改成「领地最长的轮轨铁路桥」并写 `{{rte_….record:longest_wheeled_railway_bridge@region}}`（先核对瓦洛高速铁路确实持有），或删掉这半句 |

## 迁移改了什么（不是欠账，备查）

逐条的清单在迁移脚本的日志里（`pipeline/tools/migrations/m314_figures.py` 不带参数运行时列出，从上一次提交的正文重新推一遍）。
按 macOS 构建，第一轮：170 处数值随构建改变（其中西卢阿真空磁悬浮的 10 处是两个平台构建不同，Linux 上不变）、83 处只是千位分隔符统一、
12 处措辞；复审一轮：52 张线路、地物、行政区、地点名片上 82 处（多数是纪录的说法统一：湖泊→湖、最高的山→最高峰、highest mountain→highest peak，
和「世界上」「的」一类虚词；17 处数值，其中 14 处是英文的数被纠正后中文的汉字数字一并改成记号），11 支部队的中文兵力去掉了千位逗号。
正文原来照 Linux 构建抄；换成记号后 Linux 上显示 Linux 构建的数，上面这些数值变化在线上大多不会出现。

## 部队兵力：下属之和超过上级（主助手，11 处；检查 military.strength_errors，全部进欠账名单 strength_below_exceeds）

两边都是作者写的数字，没有哪一边由构建算出，所以一处都没有自动改；下面是各处的两个数、我认为哪边对、建议 M317 怎么改。

| 部队 | 本级兵力 | 下属合计 | 判断和建议 |
|:--|--:|--:|:--|
| mil_hr1nrb 中国人民解放军 | 2,000,000 | 3,602,000（13 支） | 上级对。下属里既有各军种又有五个战区和领地战区，战区的兵力就是各军种派给它的人，算了两遍。建议：战区的 strength 写成「机关和直属」的人数，或给战区加一个「兵力来自各军种」的字段后从合计里剔除。 |
| mil_7gsnm5 美国武装部队 | 1,320,000 | 2,185,000（17 支） | 同上：各军种加上联合作战司令部，重复计算。同样的改法。 |
| mil_fs8wcx 美国国民警卫队 | 432,000 | 438,600（3 支） | 下属略多 1.5%。上级是通行的整数；建议把上级改为 438,600 的整数（440,000），或核对加州国民警卫队一项。 |
| mil_a36e16 阿瓦拉齐人民军陆军 | 46,000 | 73,000（4 支） | 下属对的可能大：四个集团军/军各有名片和下属。建议上级改为 73,000 以上并同步国家名片的现役人数。 |
| mil_zs7qdt 萨希利亚共和国守护者卫队 | 5,800 | 27,800（4 支） | 差得最多。下属里有一支是动员后的民兵规模（约 22,000）。建议：分清现役和动员兵力，下属那一支写现役数。 |
| mil_zwd0d3 阿拉齐纳氏族自卫队 | 4,000 | 16,000（5 支） | 上级写的是常备，下属写的是各氏族可召集的人数。建议统一口径（都写可召集数，或下属写常备数）。 |
| mil_nv92mc 安博哈拉联邦陆军北部军区 | 24,000 | 36,800（8 支） | 下属对的可能大（八支有名片的旅团）。建议上级改为约 37,000–40,000，并核对陆军总数。 |
| mil_0fe1r2 安博哈拉联邦陆军南部军区 | 14,000 | 17,900（5 支） | 同上，建议上级改为约 18,000–20,000。 |
| mil_0amb1e 禁军 | 3,600 | 4,000（3 支） | 差 400。建议上级改为 4,000 多一点（含机关）。 |
| mil_j7w1rs 联邦国防军（瓦尼亚） | 118,000 | 118,200（9 支） | 差 200，下属没有留机关的余量。建议上级改为 120,000 或下调一支下属。 |
| mil_qxwa2f 两国警察 | 4,400 | 4,420（3 支） | 差 20。建议上级改为 4,420 以上。 |

## 附：没有写成记号、检查也不拦的纪录说法（M314 时列出 69 处）

M314 只把和枚举说法一致的纪录换成记号；下面这些当时留作文字，原因见最后一栏。它们不算欠账（检查不报错），只是没有东西核对它们：
地图改了，这些话不会自己跟着变。「构建不核对名次」是现在的规则（`{{record:…}}` 只认第一），所以「第二大」「第三高」一类改不成记号，改动岛屿、湖泊、河流或山峰时要按这张表看一遍。

M316 把 69 处逐条对照了今天的源文件（查的是那句话还在不在，没有重新核对名次是否正确）：**38 处仍是文字**，31 处在 M314 复审那一轮已经换成记号或改掉了。
仍是文字的里面，`nat_prhp24` 两处就是上面 `record_in_prose` 的那一处，说法不成立；其余的名次对不对没有核对。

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
