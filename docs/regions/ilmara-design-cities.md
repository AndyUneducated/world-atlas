# 伊尔马拉岛设计稿 · 城市与区县

本文件由设计数据生成，是 [ilmara-design.md](ilmara-design.md) 的一部分。写 `world/divisions/ilmara.yaml`、`ilmara-wards.yaml` 和生成器 `layout` 的人照这里的数字写，不要改动人口和面积：各级合计已经用程序核对过（见总稿第九节）。

## 一、读表说明

- **位置**是城镇中心在框架里的设计公里坐标 (x, y)，原点在框架西南角；乘 2.8284 得实际公里。**偏移**是写进 `layout.districts` 的值：(位置 − 所属国家锚点) ÷ r，r = 0.42 × √(国家面积) ÷ 2.8284（韦拉马 57.5、斯特罗姆兰 48.1、雷冯 51.4、法尔肯诺德 31.5）。
- **城市代码**三个字母，全岛唯一，同时是车牌的城市代码；区划码 = 国家字母码 + 两位序号（表中的序号）；城市代码字段写成「VEL HEL」。
- 城市的中文名一律按 [语言文件](ilmara-design-lang.md) 的音译表从原文音译；英文名就是原文（去掉变音符号的写法不另设）。
- **区县**：城区（区，`subtype: borough`，中英文按意思翻译）和乡郊（县，中文音译，英文为原文加 County）。方向是区县种子相对城镇中心的方位，写进 `layout.wards` 时：城区用 0.12 倍等效半径（中心为 [0, 0]，斜向为 ±0.085），县用 0.55 倍（斜向为 ±0.389），与维德拉相同；M275 起种子后面可以再跟几个点（名片文字说在本区的地点），由写区县名片的人补。区县名片两段、合计 280 字以上。
- 产业用 `traits.industries` 已有的标签；本岛只新增一个：`fusion`（聚变能，工作区的 `economy.yaml` 里已登记）。

## 二、韦拉马王国（24 市，另有联盟区）

人口合计 11,000,000，面积合计 149,820 km²；加上联盟区 500,000 人、180 km²，数据里王国的 `population` 写 11,500,000，`area_km2` 写 150,000。语言：哈尔维语。

| 序号 | 中文名 | 原文（英文同） | 代码 | 人口 | 面积 km² | 位置 (x, y) | 偏移 | 海拔 m | 地形 | 产业 | 一句话 |
|--:|:--|:--|:--|--:|--:|:--|:--|--:|:--|:--|:--|
| 01 | 海尔米林 | Helmilinn | HEL | 2,700,000 | 6,370 | 65, 206 | -0.522, 0.104 | 12 | 峡湾尽头的冲积平地，背靠库拉山脉 | 政府、金融（主权基金）、海事服务、大学 | 王国首都，海尔米峡湾尽头的王城，联盟区嵌在它的正中 |
| 02 | 劳达萨塔姆 | Raudasatam | RAU | 1,050,000 | 4,080 | 34, 262 | -1.061, 1.078 | 8 | 外海岸深水湾，花岗岩岬角 | 造船、海洋工程、钢铁、海军舰艇 | 全岛最大的船坞城，联盟舰艇十之六七在此下水 |
| 03 | 库宁梅克 | Kuninmäk | KUN | 720,000 | 6,430 | 102, 206 | 0.122, 0.104 | 380 | 山脉东麓的台地，湖泊森林 | 大学、医药研发、精密制造、行政 | 内陆旧都，王国最老的大学和加冕教堂所在 |
| 04 | 泰赫蒂冯 | Tähtivuon | TAH | 620,000 | 7,660 | 72, 167 | -0.4, -0.574 | 25 | 南峡湾尽头，陡崖环抱 | 聚变能、超导材料、电力设备 | 「星峡湾」，王国第一座商用聚变电站所在地 |
| 05 | 卡斯基梅克 | Kaskimäk | KSK | 480,000 | 3,890 | 54, 214 | -0.713, 0.243 | 60 | 峡湾北岸的缓丘 | 机场、理工大学、航空维修、住宅 | 首都北郊的机场和大学城 |
| 06 | 梅里内姆 | Merinem | MRN | 540,000 | 3,070 | 38, 224 | -0.991, 0.417 | 15 | 峡湾口北侧的岩岬 | 海洋工程、海上风电、潜水器、海缆 | 海洋工程之都，深海采矿船和海缆船的母港 |
| 07 | 拉亚林 | Rajalinn | RAJ | 520,000 | 5,910 | 148, 200 | 0.922, 0 | 210 | 东部边境的河谷台地 | 物流、边贸、汽车电池、铁路枢纽 | 与斯特罗姆兰的马尔克斯特德隔界相连的双子城 |
| 08 | 洛纳萨塔姆 | Lounasatam | LOU | 450,000 | 6,330 | 95, 111 | 0, -1.548 | 10 | 西南海岸的沙湾 | 集装箱港、渡轮、冷链、炼化转氢能 | 王国通向南方的门户港 |
| 09 | 耶尔韦林 | Järvelinn | JRV | 410,000 | 10,830 | 112, 236 | 0.296, 0.626 | 310 | 长湖北岸，冰碛丘陵 | 造纸转生物材料、数据中心、木结构建筑 | 湖区王国一侧的中心 |
| 10 | 西尼拉海 | Sinilahe | SIN | 380,000 | 3,530 | 35, 241 | -1.043, 0.713 | 10 | 外海岸的深水蓝湾 | 海军基地、舰艇维修、声学研究 | 联盟联合舰队司令部和主基地 |
| 11 | 科尔米科斯克 | Kolmikosk | KOL | 350,000 | 6,070 | 130, 180 | 0.609, -0.348 | 260 | 三条急流汇合的河谷 | 水电、特种钢、轴承 | 内陆工业城，三座老水电站仍在运转 |
| 12 | 瓦纳萨塔姆 | Vanasatam | VSA | 330,000 | 4,090 | 47, 192 | -0.835, -0.139 | 6 | 峡湾南面的老港湾 | 渔业、鳕鱼加工、旅游、航海学校 | 中世纪商港，木栈桥和盐仓保存完好 |
| 13 | 洛希科斯克 | Lohikosk | LHK | 300,000 | 5,620 | 76, 132 | -0.33, -1.182 | 18 | 山溪入海的河口 | 鲑鱼养殖、水产饲料、食品 | 鲑鱼之城，每年洄游季封河一周 |
| 14 | 塔米西尔德 | Tammisild | TAM | 280,000 | 8,620 | 140, 150 | 0.782, -0.869 | 180 | 雨影区的平缓河谷 | 粮食、乳业、农机、啤酒 | 王国的粮仓，橡木桥是全岛最老的木桥 |
| 15 | 卡拉冯 | Kalavuon | KLV | 260,000 | 9,100 | 56, 273 | -0.678, 1.269 | 14 | 北峡湾尽头 | 渔业、水电铝业、峡湾旅游 | 北峡湾的渔港和铝城 |
| 16 | 基维兰德 | Kivirand | KVR | 240,000 | 3,190 | 65, 150 | -0.522, -0.869 | 20 | 花岗岩海岸 | 石材、电解铝、港口机械 | 「石岸」，全岛的花岗岩码头石料出自这里 |
| 17 | 库尔塔佩尔德 | Kultapeld | KTP | 230,000 | 10,930 | 134, 126 | 0.678, -1.287 | 150 | 东南内陆的麦田平原 | 粮食、酿酒、食品机械 | 「金田」，秋天麦浪一直铺到边境 |
| 18 | 许尔耶兰德 | Hyljerand | HYL | 210,000 | 5,780 | 44, 298 | -0.887, 1.704 | 9 | 北部外海岸，海豹礁群 | 渔业、海洋牧场、北方航道补给 | 王国最北的港口 |
| 19 | 苏尔梅茨 | Suurmets | SUM | 190,000 | 6,260 | 122, 205 | 0.469, 0.087 | 340 | 大森林中的湖间高地 | 林业、木材工程、狩猎旅游 | 被森林包围的木材城 |
| 20 | 波希拉克斯 | Pohilaks | PHL | 170,000 | 8,350 | 100, 262 | 0.087, 1.078 | 420 | 北部山谷，冬季多雪 | 滑雪、木材、水电 | 王国的冬季运动中心 |
| 21 | 霍贝梅克 | Hobemäk | HOB | 160,000 | 6,010 | 99, 186 | 0.07, -0.243 | 780 | 山脉东坡的矿山台地 | 银铅矿、稀有金属、矿山机械 | 老银矿城，矿井改成了中微子实验室 |
| 22 | 卡里萨尔 | Karisaar | KRS | 150,000 | 1,520 | 18, 232 | -1.339, 0.556 | 5 | 外海礁岛群 | 渔业、海上风电运维、灯塔 | 卡里群岛的岛城，靠渡轮和直升机通勤 |
| 23 | 库尔盖拉 | Kurgela | KRG | 140,000 | 7,540 | 114, 172 | 0.33, -0.487 | 300 | 鹤湖湿地边的缓坡 | 湿地保护、乳业、疗养 | 鹤的故乡，春秋两季全城观鸟 |
| 24 | 耶拉克斯 | Jäälaks | JAL | 120,000 | 8,640 | 63, 236 | -0.556, 0.626 | 420 | 主峰下的冰川谷 | 冰川旅游、水电、登山 | 泰万托恩峰脚下的冰川小城 |
| 25 | 联盟区 | Liidupiir（哈）/ Bondsdistrikt（梅）/ Union District | UD | 500,000 | 180 | 66, 211.6 | -0.504, 0.202 | 10 | 峡湾尽头北岸的王冠岬，三面被首都包围，一面临水 | 联盟机关、外交、会议、大学 | 四国共用的首都区，`special_status: union_district` |

## 三、斯特罗姆兰共和国（20 市）

人口合计 9,000,000，面积合计 105,000 km²。语言：梅斯克语。

| 序号 | 中文名 | 原文（英文同） | 代码 | 人口 | 面积 km² | 位置 (x, y) | 偏移 | 海拔 m | 地形 | 产业 | 一句话 |
|--:|:--|:--|:--|--:|--:|:--|:--|--:|:--|:--|:--|
| 01 | 奥斯特蒙德 | Oostermond | OST | 2,100,000 | 4,710 | 203, 207 | -0.042, 0.457 | 6 | 弗卢特河口湾的尽头，低地 | 政府、软件、人工智能、金融科技 | 共和国首都，河口两岸的软件之都 |
| 02 | 利赫特费尔德 | Lichtveld | LIC | 1,150,000 | 4,440 | 188, 216 | -0.353, 0.644 | 18 | 河谷平原 | 芯片制造、光刻设备、半导体材料 | 「光原」，全岛七成的先进制程晶圆厂 |
| 03 | 科普曼斯堡 | Koopmansborg | KOP | 740,000 | 4,900 | 224, 197 | 0.395, 0.249 | 5 | 河口湾南岸的老商埠 | 银行、保险、大宗商品、联盟中央银行 | 老商人城，联盟中央银行所在地 |
| 04 | 布滕港 | Butenhaven | BUT | 580,000 | 3,600 | 240, 220 | 0.727, 0.727 | 4 | 河口外的填海深水港 | 集装箱港、自动化码头、物流 | 全岛吞吐量最大的港口 |
| 05 | 斯万布鲁格 | Swaanbrugge | SWA | 500,000 | 4,340 | 176, 226 | -0.603, 0.852 | 40 | 河畔的大学城 | 大学、人工智能研究、机器人 | 天鹅桥大学城，「天鹅桥学派」的发源地 |
| 06 | 伊森坎普 | Iesenkamp | IES | 430,000 | 5,210 | 172, 190 | -0.686, 0.104 | 95 | 平原西缘的高田 | 工业机器人、电动汽车、传感器 | 机器人之城 |
| 07 | 马尔克斯特德 | Markstede | MAR | 380,000 | 3,840 | 158, 201 | -0.977, 0.333 | 190 | 西部边境的河谷 | 物流、边贸、电池、铁路枢纽 | 与王国的拉亚林隔界相连的双子城 |
| 08 | 叙德港 | Süderhaven | SUD | 350,000 | 6,290 | 252, 140 | 0.977, -0.935 | 5 | 东南海岸的沙嘴港 | 氢能港、渔业、海上风电 | 共和国的能源港 |
| 09 | 弗卢特丹 | Vloetdam | VLO | 310,000 | 3,430 | 165, 232 | -0.831, 0.977 | 120 | 高地边缘的峡口，大坝船闸 | 水电、数据中心、航运 | 弗卢特大坝之城，算力中心沿水库排开 |
| 10 | 格鲁讷沃尔德 | Groenewold | GRW | 280,000 | 5,110 | 190, 180 | -0.312, -0.104 | 45 | 平原上的大片林地 | 农业科技、种业、木材 | 绿林，垂直农场和种子银行 |
| 11 | 梅伦迪克 | Mölendiek | MOL | 270,000 | 7,010 | 230, 160 | 0.52, -0.52 | 2 | 东部平原的围垦低地 | 围垦农业、风电、水利工程 | 风车和堤坝的围垦地 |
| 12 | 布拉克梅尔 | Braakmeer | BRA | 260,000 | 6,450 | 178, 160 | -0.561, -0.52 | 60 | 布拉克湖畔 | 光学、激光、医疗器械 | 湖畔的光学城 |
| 13 | 埃尔曾霍尔斯特 | Elzenhorst | ELZ | 250,000 | 6,380 | 215, 232 | 0.208, 0.977 | 45 | 桤木林高地 | 无人机、家具、国防电子 | 桤木林里的无人机试飞场 |
| 14 | 维特丁 | Witteduun | WIT | 240,000 | 3,440 | 254, 170 | 1.018, -0.312 | 8 | 东海岸的白色沙丘 | 海滨度假、风电、疗养 | 白沙丘海滨 |
| 15 | 诺德科格 | Noordkoog | NOK | 230,000 | 2,980 | 248, 236 | 0.894, 1.06 | 3 | 东北海岸的围垦地 | 围垦农业、乳业、盐业 | 北围垦地，奶酪和海盐 |
| 16 | 斯滕堡 | Steenborg | STE | 220,000 | 11,310 | 205, 130 | 0, -1.143 | 140 | 南部石丘 | 陶瓷、建材、陆军驻地 | 石堡，联盟陆军东部军的驻地 |
| 17 | 林德布鲁克 | Lindebroek | LIN | 210,000 | 5,600 | 200, 160 | -0.104, -0.52 | 25 | 椴树低地 | 食品、仿制药、包装 | 椴树泽，共和国的食品工业带 |
| 18 | 罗德克利弗 | Roodeklif | ROO | 180,000 | 3,280 | 246, 186 | 0.852, 0.021 | 22 | 东海岸的红砂岩崖 | 渔业、海军基地、海岸警卫 | 红崖，共和国海岸警卫队的母港 |
| 19 | 海德坎普 | Heidekamp | HEI | 170,000 | 9,390 | 185, 135 | -0.416, -1.039 | 110 | 南部石楠荒原 | 光伏、陆军训练场、养蜂 | 石楠荒原上的光伏田和靶场 |
| 20 | 博芬瓦特尔 | Bovenwater | BOV | 150,000 | 3,290 | 151, 238 | -1.122, 1.101 | 255 | 霍佩湖东南岸 | 湖滨度假、主权云、会议 | 湖畔的会议和数据小城 |

## 四、雷冯邦联（14 市）

人口合计 5,000,000，面积合计 120,000 km²。语言：哈尔维语。

| 序号 | 中文名 | 原文（英文同） | 代码 | 人口 | 面积 km² | 位置 (x, y) | 偏移 | 海拔 m | 地形 | 产业 | 一句话 |
|--:|:--|:--|:--|--:|--:|:--|:--|--:|:--|:--|:--|
| 01 | 雷冯托尔 | Revontor | REV | 860,000 | 6,070 | 152, 272 | 0.039, -0.447 | 290 | 上湖畔的高地盆地 | 联邦机关、银行、保险、外交 | 邦联的联邦城，议事广场上仍举手表决 |
| 02 | 库尔达西尔德 | Kuldasild | KDS | 680,000 | 9,120 | 170, 262 | 0.389, -0.642 | 240 | 高地东缘的河谷 | 私人银行、大宗商品贸易、资产管理 | 「金桥」，全岛的私人银行之都 |
| 03 | 凯洛瓦尔 | Kellovaar | KEL | 540,000 | 4,530 | 118, 270 | -0.622, -0.486 | 450 | 湖区的丘陵 | 精密仪器、钟表、光学、测量设备 | 钟岭，一座做钟表和仪器的山城 |
| 04 | 罗胡拉克斯 | Rohulaks | ROH | 490,000 | 4,590 | 100, 285 | -0.972, -0.194 | 380 | 背风的山谷 | 制药、生物技术、化学 | 「药草谷」，三大药厂的总部 |
| 05 | 拉胡林 | Rahulinn | RAH | 420,000 | 4,360 | 132, 258 | -0.35, -0.719 | 275 | 霍佩湖北岸 | 法院、律师、仲裁、制药总部 | 和平堡，联盟法院所在地 |
| 06 | 图利阿利克 | Tuliallik | TUL | 330,000 | 10,210 | 152, 296 | 0.039, 0.019 | 410 | 火山南麓的地热田 | 地热、铝业、温室农业、数据中心 | 火泉，全城用地热取暖 |
| 07 | 波希萨塔姆 | Pohisatam | PHS | 290,000 | 14,250 | 140, 343 | -0.194, 0.933 | 6 | 北海岸的峡湾港 | 渔业、极地航运、海岸警卫 | 邦联的北方港，冬季要破冰船开道 |
| 08 | 伊达兰德 | Idarand | IDA | 260,000 | 9,630 | 246, 268 | 1.866, -0.525 | 8 | 东北海岸的砾石滩 | 港口、水产、药厂、会议 | 邦联唯一的东岸港口 |
| 09 | 基维拉克斯 | Kivilaks | KVL | 250,000 | 12,900 | 205, 270 | 1.069, -0.486 | 360 | 东部山地的石谷 | 水电、矿业、山地要塞 | 「国家堡垒」的入口，山体里是邦联的指挥所 |
| 10 | 科伊武拉克斯 | Koivulaks | KOI | 240,000 | 10,810 | 88, 305 | -1.205, 0.194 | 330 | 桦树山谷 | 水电、木材、冬季运动 | 桦谷，越野滑雪的故乡 |
| 11 | 卡克斯耶尔夫 | Kaksjärv | KAK | 200,000 | 7,850 | 114, 290 | -0.7, -0.097 | 430 | 双湖之间的地峡 | 精密机械、奶酪、钟表零件 | 双湖之间的手艺小城 |
| 12 | 苏西冯 | Susivuon | SUS | 180,000 | 7,130 | 64, 324 | -1.672, 0.564 | 10 | 西北峡湾 | 水电、渔业、峡湾旅游 | 狼峡湾，邦联唯一的西岸出海口 |
| 13 | 耶内姆 | Jäänem | JNM | 150,000 | 8,290 | 205, 320 | 1.069, 0.486 | 12 | 东北苔原海岸 | 风电、驯鹿、雷达站 | 冰岬，苔原尽头的风电和雷达城 |
| 14 | 波罗通图尔 | Porotuntur | POR | 110,000 | 10,260 | 185, 300 | 0.68, 0.097 | 520 | 内陆苔原高地 | 驯鹿牧业、稀土矿、极光旅游 | 驯鹿冻原，邦联人口最少的州 |

## 五、法尔肯诺德大公国（12 市）

人口合计 4,500,000，面积合计 45,000 km²。语言：梅斯克语。

| 序号 | 中文名 | 原文（英文同） | 代码 | 人口 | 面积 km² | 位置 (x, y) | 偏移 | 海拔 m | 地形 | 产业 | 一句话 |
|--:|:--|:--|:--|--:|--:|:--|:--|--:|:--|:--|:--|
| 01 | 赫尔托格斯港 | Hertogshaven | HER | 1,350,000 | 3,460 | 199, 72 | 0.921, 0.127 | 5 | 半岛东岸的天然良港 | 航运公司、船舶登记、银行、基金 | 大公国首都，全岛的航运和基金中心 |
| 02 | 索讷丁 | Sonneduun | SON | 620,000 | 3,910 | 134, 60 | -1.143, -0.254 | 10 | 西岸向阳的沙丘海岸 | 电影、游戏、流媒体、旅游 | 太阳丘，全岛的片场和游戏工作室 |
| 03 | 安克维克 | Ankerwiek | ANK | 480,000 | 3,740 | 205, 88 | 1.111, 0.635 | 6 | 半岛东北的锚地 | 修船、渡轮、邮轮、船舶设备 | 锚坊，邮轮和渡轮的母港 |
| 04 | 尼维克 | Niewiek | NWK | 430,000 | 3,640 | 160, 84 | -0.317, 0.508 | 80 | 半岛中部的丘间盆地 | 游戏、动画、设计学院、电竞 | 新坊，游戏公司的大本营 |
| 05 | 斯特伦胡克 | Sterrenhoek | STR | 320,000 | 3,570 | 184, 46 | 0.444, -0.698 | 15 | 半岛东南角的海岬 | 航天发射、卫星、联盟航天局 | 星角，联盟航天局和发射场所在地 |
| 06 | 格拉弗布鲁格 | Graafbrugge | GRA | 260,000 | 4,790 | 148, 98 | -0.698, 0.952 | 70 | 北部边境的河桥 | 边贸、物流、免税购物 | 伯爵桥，进出大公国的陆上门户 |
| 07 | 罗森霍弗 | Rosenhove | ROS | 240,000 | 3,270 | 178, 84 | 0.254, 0.508 | 45 | 温暖的东坡丘陵 | 花卉、香水、养老 | 玫瑰庭，全岛的花卉拍卖市场 |
| 08 | 德鲁芬贝格 | Druvenberg | DRU | 210,000 | 5,120 | 166, 64 | -0.127, -0.127 | 160 | 向阳的山坡 | 葡萄酒、旅游、美食 | 葡萄山，全岛唯一成规模的葡萄酒产区 |
| 09 | 韦斯特丁 | Westerduun | WSD | 190,000 | 5,040 | 134, 80 | -1.143, 0.381 | 12 | 西岸的风口沙丘 | 冲浪、风电、摄影外景 | 西沙丘，风大浪高的外景地 |
| 10 | 菲尔胡克 | Vuurhoek | VUR | 180,000 | 4,160 | 158, 32 | -0.381, -1.143 | 20 | 半岛最南端 | 灯塔、渔业、旅游 | 灯火角，全岛最南的灯塔 |
| 11 | 比斯霍普斯沃尔德 | Bisschopswold | BIS | 150,000 | 3,770 | 180, 97 | 0.317, 0.921 | 210 | 北部丘陵林地 | 主教座堂、林业、修道院啤酒 | 主教林，大公国的宗教古城 |
| 12 | 利赫托格 | Lichtoog | LOG | 70,000 | 530 | 175, 14 | 0.159, -1.714 | 8 | 南方外海的小岛 | 测控站、自然保护、离岸登记 | 光屿，发射场的测控岛 |

## 六、区县表

每个城市一张表；人口、面积合计等于上表该市的数字。共 370 个区县：城区 230 个，县 140 个（含联盟区的 5 个区）。

### 海尔米林 Helmilinn（VEL-01，2,700,000 人，6,370 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 老堡区 | Old Castle District | Vanalinn | 城区 | 中心 | 243,000 | 54 | government, tourism, heritage |
| 02 | 王港区 | King Harbour District | Kuninsatam | 城区 | 西 | 324,000 | 72 | finance, port, commerce |
| 03 | 蓝岸区 | Blue Shore District | Sinirand | 城区 | 北 | 432,000 | 96 | residential, education |
| 04 | 船坞岬区 | Dock Cape District | Telaknem | 城区 | 西南 | 351,000 | 78 | shipbuilding, manufacturing |
| 05 | 星丘区 | Star Hill District | Tähtimäk | 城区 | 东 | 378,000 | 84 | research, tech, residential |
| 06 | 新集市区 | New Market District | Uustor | 城区 | 南 | 405,000 | 90 | commerce, retail, residential |
| 07 | 科伊武塞尔格县 | Koivuselg County | Koivuselg | 县 | 东北 | 297,000 | 2,990 | residential, forestry, hydropower |
| 08 | 洛希苏县 | Lohisuu County | Lohisuu | 县 | 东南 | 270,000 | 2,906 | residential, aquaculture, logistics |

### 劳达萨塔姆 Raudasatam（VEL-02，1,050,000 人，4,080 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 大船坞区 | Great Dock District | Suurtelak | 城区 | 中心 | 189,000 | 42 | shipbuilding, defence |
| 02 | 铁工厂区 | Iron Works District | Raudtehas | 城区 | 北 | 158,000 | 35 | manufacturing |
| 03 | 锚湾区 | Anchor Bay District | Ankurlahe | 城区 | 南 | 168,000 | 37 | port, logistics |
| 04 | 铁匠村区 | Smith Village District | Seppekyl | 城区 | 东 | 147,000 | 33 | residential, manufacturing |
| 05 | 灯塔岬区 | Beacon Cape District | Majaknem | 城区 | 西 | 126,000 | 28 | residential, research |
| 06 | 卡亚克卡里县 | Kajakkari County | Kajakkari | 县 | 西北 | 126,000 | 1,930 | fishing, wind |
| 07 | 门德瓦尔县 | Mändevaar County | Mändevaar | 县 | 东 | 136,000 | 1,975 | forestry, residential |

### 库宁梅克 Kuninmäk（VEL-03，720,000 人，6,430 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 王冠教堂区 | Crown Church District | Kroonkirik | 城区 | 中心 | 115,000 | 36 | heritage, education, government |
| 02 | 学院丘区 | Academy Hill District | Koolmäk | 城区 | 北 | 130,000 | 41 | education, research |
| 03 | 药草花园区 | Herb Garden District | Rohuaed | 城区 | 东 | 122,000 | 38 | pharma, research |
| 04 | 下集市区 | Lower Market District | Alator | 城区 | 南 | 137,000 | 43 | commerce, manufacturing |
| 05 | 希尔韦梅茨县 | Hirvemets County | Hirvemets | 县 | 西 | 101,000 | 3,075 | forestry, hunting |
| 06 | 皮特凯努尔姆县 | Pitkenurm County | Pitkenurm | 县 | 东南 | 115,000 | 3,197 | agriculture, dairy |

### 泰赫蒂冯 Tähtivuon（VEL-04，620,000 人，7,660 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 星湾区 | Star Bay District | Tähtilahe | 城区 | 中心 | 112,000 | 35 | port, commerce |
| 02 | 电厂岸区 | Power Shore District | Voimrand | 城区 | 西 | 99,000 | 31 | fusion, research |
| 03 | 新工厂区 | New Works District | Uustehas | 城区 | 北 | 112,000 | 35 | manufacturing |
| 04 | 岩塔区 | Rock Tower District | Kaljutorn | 城区 | 南 | 93,000 | 29 | residential |
| 05 | 叙韦冯县 | Syvävuon County | Syvävuon | 县 | 西 | 93,000 | 3,665 | fishing, tourism |
| 06 | 科特凯沃尔县 | Kotkevuor County | Kotkevuor | 县 | 东 | 111,000 | 3,865 | hydropower, conservation |

### 卡斯基梅克 Kaskimäk（VEL-05，480,000 人，3,890 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 机场广场区 | Air Square District | Lentoväli | 城区 | 中心 | 87,000 | 27 | aviation, logistics |
| 02 | 学院公园区 | Academy Park District | Koolpuist | 城区 | 东 | 96,000 | 30 | education, research, tech |
| 03 | 桤木集市区 | Alder Market District | Leppetor | 城区 | 南 | 96,000 | 30 | residential, commerce |
| 04 | 小湾区 | Little Bay District | Pienlahe | 城区 | 西 | 77,000 | 24 | residential |
| 05 | 库斯塞尔格县 | Kuusselg County | Kuusselg | 县 | 北 | 62,000 | 1,890 | forestry |
| 06 | 马尔亚努尔姆县 | Marjanurm County | Marjanurm | 县 | 东北 | 62,000 | 1,889 | agriculture, dairy |

### 梅里内姆 Merinem（VEL-06，540,000 人，3,070 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 浪港区 | Wave Harbour District | Aaltosatam | 城区 | 中心 | 97,000 | 30 | port, manufacturing |
| 02 | 海工厂区 | Sea Works District | Meritehas | 城区 | 南 | 97,000 | 30 | manufacturing, research |
| 03 | 风岬区 | Wind Cape District | Tuulnem | 城区 | 西 | 81,000 | 25 | wind, research |
| 04 | 渔夫村区 | Fisher Village District | Kalurkyl | 城区 | 北 | 92,000 | 29 | fishing, residential |
| 05 | 许尔耶拉海县 | Hyljelahe County | Hyljelahe | 县 | 北 | 87,000 | 1,481 | fishing, conservation |
| 06 | 利夫兰德县 | Liivrand County | Liivrand | 县 | 东 | 86,000 | 1,475 | residential, tourism |

### 拉亚林 Rajalinn（VEL-07，520,000 人，5,910 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 边境集市区 | Border Market District | Rajator | 城区 | 中心 | 94,000 | 29 | commerce, logistics |
| 02 | 铁路广场区 | Rail Square District | Rataväli | 城区 | 东 | 94,000 | 29 | logistics, manufacturing |
| 03 | 新家园区 | New Home District | Uuskodu | 城区 | 北 | 88,000 | 28 | residential |
| 04 | 下桥区 | Lower Bridge District | Alasild | 城区 | 南 | 83,000 | 26 | battery, manufacturing |
| 05 | 塔米努尔姆县 | Tamminurm County | Tamminurm | 县 | 西 | 83,000 | 2,926 | agriculture |
| 06 | 苏西梅茨县 | Susimets County | Susimets | 县 | 西北 | 78,000 | 2,872 | forestry |

### 洛纳萨塔姆 Lounasatam（VEL-08，450,000 人，6,330 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 南港区 | South Harbour District | Etelsatam | 城区 | 中心 | 90,000 | 28 | port, logistics |
| 02 | 沙湾区 | Sand Bay District | Liivlahe | 城区 | 西 | 72,000 | 22 | residential, tourism |
| 03 | 商街区 | Trade Street District | Kaupkat | 城区 | 北 | 81,000 | 25 | commerce, trade |
| 04 | 寒岸区 | Cold Shore District | Kylmerand | 城区 | 东 | 72,000 | 22 | food, logistics |
| 05 | 卡拉苏县 | Kalasuu County | Kalasuu | 县 | 南 | 68,000 | 3,123 | fishing, aquaculture |
| 06 | 莱佩索县 | Leppesoo County | Leppesoo | 县 | 东北 | 67,000 | 3,110 | agriculture, conservation |

### 耶尔韦林 Järvelinn（VEL-09，410,000 人，10,830 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 湖集市区 | Lake Market District | Järvetor | 城区 | 中心 | 82,000 | 26 | commerce, government |
| 02 | 坝急流区 | Dam Rapids District | Padakosk | 城区 | 西 | 70,000 | 22 | hydropower, manufacturing |
| 03 | 绿公园区 | Green Park District | Viherpuist | 城区 | 东 | 74,000 | 23 | residential, datacenter |
| 04 | 桦工厂区 | Birch Works District | Koivutehas | 城区 | 北 | 70,000 | 22 | manufacturing, forestry |
| 05 | 豪格拉海县 | Hauglahe County | Hauglahe | 县 | 南 | 57,000 | 5,369 | fishing, tourism |
| 06 | 卡鲁梅茨县 | Karumets County | Karumets | 县 | 北 | 57,000 | 5,368 | forestry, hunting |

### 西尼拉海 Sinilahe（VEL-10，380,000 人，3,530 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 蓝港区 | Blue Harbour District | Sinisatam | 城区 | 中心 | 99,000 | 45 | defence, port |
| 02 | 海城墙区 | Sea Rampart District | Merivall | 城区 | 南 | 83,000 | 38 | defence, shipbuilding |
| 03 | 海学院区 | Sea Academy District | Merikool | 城区 | 北 | 76,000 | 35 | education, research, defence |
| 04 | 卡里萨尔姆县 | Karisalm County | Karisalm | 县 | 西 | 61,000 | 1,706 | fishing, defence |
| 05 | 皮赫拉梅克县 | Pihlamäk County | Pihlamäk | 县 | 东 | 61,000 | 1,706 | residential, agriculture |

### 科尔米科斯克 Kolmikosk（VEL-11，350,000 人，6,070 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 三桥区 | Three Bridge District | Kolmisild | 城区 | 中心 | 91,000 | 41 | commerce, manufacturing |
| 02 | 铁广场区 | Iron Square District | Raudväli | 城区 | 东 | 84,000 | 38 | manufacturing |
| 03 | 电厂急流区 | Power Rapids District | Voimkosk | 城区 | 北 | 63,000 | 29 | hydropower |
| 04 | 于莱约吉县 | Yläjogi County | Yläjogi | 县 | 西 | 56,000 | 2,981 | forestry, hydropower |
| 05 | 基维佩尔德县 | Kivipeld County | Kivipeld | 县 | 南 | 56,000 | 2,981 | agriculture, mining |

### 瓦纳萨塔姆 Vanasatam（VEL-12，330,000 人，4,090 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 老商区 | Old Trade District | Vanakaup | 城区 | 中心 | 79,000 | 36 | heritage, tourism, commerce |
| 02 | 鱼集市区 | Fish Market District | Kalator | 城区 | 西 | 73,000 | 33 | fishing, food |
| 03 | 船学院区 | Ship Academy District | Laivkool | 城区 | 北 | 66,000 | 30 | education, port |
| 04 | 穆斯泰卡尔尤县 | Mustekalju County | Mustekalju | 县 | 南 | 56,000 | 1,996 | fishing, tourism |
| 05 | 库斯拉克斯县 | Kuuslaks County | Kuuslaks | 县 | 东 | 56,000 | 1,995 | forestry, residential |

### 洛希科斯克 Lohikosk（VEL-13，300,000 人，5,620 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 鲑集市区 | Salmon Market District | Lohitor | 城区 | 中心 | 78,000 | 35 | aquaculture, food, commerce |
| 02 | 下港区 | Lower Harbour District | Alasatam | 城区 | 西 | 66,000 | 30 | port, fishing |
| 03 | 磨坊街区 | Mill Street District | Myllekat | 城区 | 东 | 60,000 | 27 | food, manufacturing |
| 04 | 普纳卡尔尤县 | Punakalju County | Punakalju | 县 | 北 | 48,000 | 2,764 | aquaculture, tourism |
| 05 | 于莱科斯克县 | Yläkosk County | Yläkosk | 县 | 东 | 48,000 | 2,764 | hydropower, forestry |

### 塔米西尔德 Tammisild（VEL-14，280,000 人，8,620 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 橡集市区 | Oak Market District | Tammitor | 城区 | 中心 | 73,000 | 33 | commerce, food |
| 02 | 磨坊岸区 | Mill Shore District | Myllerand | 城区 | 南 | 61,000 | 28 | food, manufacturing |
| 03 | 谷物广场区 | Grain Square District | Viljaväli | 城区 | 东 | 56,000 | 25 | agriculture, logistics |
| 04 | 彭约吉县 | Pienjogi County | Pienjogi | 县 | 北 | 45,000 | 4,267 | agriculture, dairy |
| 05 | 库尔盖努尔姆县 | Kurgenurm County | Kurgenurm | 县 | 西 | 45,000 | 4,267 | agriculture, conservation |

### 卡拉冯 Kalavuon（VEL-15，260,000 人，9,100 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 鱼港区 | Fish Harbour District | Kalasatam | 城区 | 中心 | 68,000 | 31 | fishing, port |
| 02 | 白工厂区 | White Works District | Valgetehas | 城区 | 东 | 57,000 | 26 | manufacturing, hydropower |
| 03 | 峡湾街区 | Fjord Street District | Vuonkat | 城区 | 西 | 47,000 | 21 | tourism, commerce |
| 04 | 耶约吉县 | Jääjogi County | Jääjogi | 县 | 北 | 44,000 | 4,511 | hydropower, conservation |
| 05 | 科特凯卡尔尤县 | Kotkekalju County | Kotkekalju | 县 | 南 | 44,000 | 4,511 | fishing, tourism |

### 基维兰德 Kivirand（VEL-16，240,000 人，3,190 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 石港区 | Stone Harbour District | Kivisatam | 城区 | 中心 | 63,000 | 29 | port, manufacturing |
| 02 | 黑工厂区 | Black Works District | Mustetehas | 城区 | 南 | 53,000 | 24 | manufacturing |
| 03 | 铁匠丘区 | Smith Hill District | Seppemäk | 城区 | 东 | 48,000 | 22 | residential, manufacturing |
| 04 | 瓦尔盖卡尔尤县 | Valgekalju County | Valgekalju | 县 | 北 | 38,000 | 1,558 | mining |
| 05 | 门德兰德县 | Mänderand County | Mänderand | 县 | 南 | 38,000 | 1,557 | fishing, forestry |

### 库尔塔佩尔德 Kultapeld（VEL-17，230,000 人，10,930 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 黄金集市区 | Golden Market District | Kultator | 城区 | 中心 | 60,000 | 27 | commerce, food |
| 02 | 谷物塔区 | Grain Tower District | Viljatorn | 城区 | 北 | 50,000 | 23 | food, manufacturing |
| 03 | 下村区 | Lower Village District | Alakyl | 城区 | 南 | 46,000 | 21 | residential |
| 04 | 苏尔佩尔德县 | Suurpeld County | Suurpeld | 县 | 东 | 37,000 | 5,430 | agriculture |
| 05 | 彭瓦尔县 | Pienvaar County | Pienvaar | 县 | 西 | 37,000 | 5,429 | agriculture, orchard |

### 许尔耶兰德 Hyljerand（VEL-18，210,000 人，5,780 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 海豹港区 | Seal Harbour District | Hyljesatam | 城区 | 中心 | 54,000 | 25 | fishing, port |
| 02 | 北灯塔区 | North Beacon District | Pohimajak | 城区 | 北 | 42,000 | 19 | logistics, defence |
| 03 | 渔夫岸区 | Fisher Shore District | Kalurrand | 城区 | 南 | 42,000 | 19 | fishing, residential |
| 04 | 卢米内姆县 | Luminem County | Luminem | 县 | 北 | 36,000 | 2,859 | conservation, fishing |
| 05 | 苏西拉克斯县 | Susilaks County | Susilaks | 县 | 东 | 36,000 | 2,858 | forestry, hunting |

### 苏尔梅茨 Suurmets（VEL-19，190,000 人，6,260 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 大集市区 | Great Market District | Suurtor | 城区 | 中心 | 65,000 | 30 | commerce, forestry |
| 02 | 云杉工厂区 | Spruce Works District | Kuustehas | 城区 | 东 | 49,000 | 22 | manufacturing, forestry |
| 03 | 穆斯泰耶尔夫县 | Mustejärv County | Mustejärv | 县 | 北 | 38,000 | 3,104 | forestry, tourism |
| 04 | 卡鲁塞尔格县 | Karuselg County | Karuselg | 县 | 南 | 38,000 | 3,104 | forestry, hunting |

### 波希拉克斯 Pohilaks（VEL-20，170,000 人，8,350 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 雪集市区 | Snow Market District | Lumitor | 城区 | 中心 | 58,000 | 26 | ski, tourism, commerce |
| 02 | 北桥区 | North Bridge District | Pohisild | 城区 | 北 | 41,000 | 19 | residential, hydropower |
| 03 | 哈拉瓦尔县 | Hallavaar County | Hallavaar | 县 | 西 | 36,000 | 4,170 | ski, forestry |
| 04 | 波罗努尔姆县 | Poronurm County | Poronurm | 县 | 东 | 35,000 | 4,135 | forestry, pastoral |

### 霍贝梅克 Hobemäk（VEL-21，160,000 人，6,010 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 银集市区 | Silver Market District | Hobetor | 城区 | 中心 | 51,000 | 23 | commerce, mining |
| 02 | 矿丘区 | Mine Hill District | Kaivosmäk | 城区 | 西 | 45,000 | 20 | mining, research |
| 03 | 于莱塞尔格县 | Yläselg County | Yläselg | 县 | 北 | 32,000 | 2,984 | mining, conservation |
| 04 | 屈尔马利克县 | Kylmallik County | Kylmallik | 县 | 南 | 32,000 | 2,983 | tourism, forestry |

### 卡里萨尔 Karisaar（VEL-22，150,000 人，1,520 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 礁港区 | Skerry Harbour District | Karisatam | 城区 | 中心 | 54,000 | 25 | fishing, port |
| 02 | 风工厂区 | Wind Works District | Tuultehas | 城区 | 北 | 36,000 | 16 | wind, manufacturing |
| 03 | 马亚克萨尔县 | Majaksaar County | Majaksaar | 县 | 西 | 30,000 | 740 | fishing, conservation |
| 04 | 卡亚克萨尔姆县 | Kajaksalm County | Kajaksalm | 县 | 南 | 30,000 | 739 | fishing, tourism |

### 库尔盖拉 Kurgela（VEL-23，140,000 人，7,540 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 鹤集市区 | Crane Market District | Kurgetor | 城区 | 中心 | 48,000 | 22 | commerce, healthcare |
| 02 | 泉公园区 | Spring Park District | Allikpuist | 城区 | 东 | 34,000 | 15 | healthcare, tourism |
| 03 | 库尔盖索县 | Kurgesoo County | Kurgesoo | 县 | 西 | 29,000 | 3,752 | conservation, dairy |
| 04 | 莱佩努尔姆县 | Leppenurm County | Leppenurm | 县 | 南 | 29,000 | 3,751 | dairy, agriculture |

### 耶拉克斯 Jäälaks（VEL-24，120,000 人，8,640 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 冰集市区 | Ice Market District | Jäätor | 城区 | 中心 | 43,000 | 20 | tourism, commerce |
| 02 | 坝村区 | Dam Village District | Padakyl | 城区 | 南 | 29,000 | 13 | hydropower |
| 03 | 泰瓦斯塞尔格县 | Taivasselg County | Taivasselg | 县 | 东 | 24,000 | 4,304 | tourism, conservation |
| 04 | 瓦尔盖拉克斯县 | Valgelaks County | Valgelaks | 县 | 北 | 24,000 | 4,303 | ski, tourism |

### 联盟区 Union District（VEL-25，500,000 人，180 km²）

联盟区的五个区都是城区，原文有哈尔维语和梅斯克语两个名字，都写进 `names`。

| 序号 | 中文名 | 英文名 | 哈尔维语 | 梅斯克语 | 方向 | 人口 | 面积 km² | 产业 | 内容 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|:--|
| 01 | 议会岬区 | Parliament Point Quarter | Käräjnem | Raadhoofd | 中心 | 60,000 | 22 | government,heritage | 联盟议会、理事会宫、四桨广场，王冠岬尖端 |
| 02 | 执委会区 | Commission Quarter | Liidukoda | Bondshuus | 北 | 90,000 | 30 | government,defence | 执行委员会和十个部、联合总参谋部 |
| 03 | 使团区 | Missions Quarter | Rahuaed | Vredetuin | 东 | 80,000 | 34 | government,residential | 四国常驻代表团和外国使团，花园街区 |
| 04 | 王冠码头区 | Crown Quay Quarter | Kroonrand | Kroonkade | 西 | 150,000 | 40 | residential,education,media | 旧王家船坞改建的住宅、联盟大学、新闻中心、区政务厅 |
| 05 | 新岸区 | New Shore Quarter | Uusrand | Niestrand | 东北 | 120,000 | 54 | government,conference,residential | 六个部、统计局、会议中心和新住宅区 |

### 奥斯特蒙德 Oostermond（STR-01，2,100,000 人，4,710 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 老集市区 | Old Market District | Oudemarkt | 城区 | 中心 | 189,000 | 42 | heritage, government, tourism |
| 02 | 议会广场区 | Council Square District | Raadplein | 城区 | 北 | 252,000 | 56 | government, finance |
| 03 | 新码头区 | New Quay District | Niekade | 城区 | 东 | 294,000 | 65 | tech, ai, port |
| 04 | 交易所坊区 | Exchange Quarter District | Beurswiek | 城区 | 南 | 273,000 | 61 | finance, commerce |
| 05 | 西花园区 | West Garden District | Westertuin | 城区 | 西 | 315,000 | 70 | residential, education |
| 06 | 铁路门区 | Rail Gate District | Spoorpoort | 城区 | 东北 | 273,000 | 61 | logistics, residential |
| 07 | 赖格布鲁克县 | Reigerbroek County | Reigerbroek | 县 | 西北 | 252,000 | 2,178 | agriculture, conservation |
| 08 | 兰格迪克县 | Langediek County | Langediek | 县 | 东南 | 252,000 | 2,177 | agriculture, residential |

### 利赫特费尔德 Lichtveld（STR-02，1,150,000 人，4,440 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 光广场区 | Light Square District | Lichtplein | 城区 | 中心 | 161,000 | 36 | commerce, semiconductor |
| 02 | 工厂原区 | Works Field District | Fabriekveld | 城区 | 东 | 207,000 | 46 | semiconductor, manufacturing |
| 03 | 新田区 | New Camp District | Niekamp | 城区 | 北 | 173,000 | 38 | semiconductor, research |
| 04 | 学堂院区 | School Court District | Schoolhof | 城区 | 西 | 161,000 | 36 | education, research |
| 05 | 水道码头区 | Waterway Quay District | Vaartkade | 城区 | 南 | 161,000 | 36 | logistics, residential |
| 06 | 科伦费尔德县 | Korenveld County | Korenveld | 县 | 北 | 138,000 | 2,100 | agriculture |
| 07 | 维尔根纳县 | Wilgenaa County | Wilgenaa | 县 | 南 | 149,000 | 2,148 | agriculture, residential |

### 科普曼斯堡 Koopmansborg（STR-03，740,000 人，4,900 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 商人院区 | Merchant Court District | Koopmanshof | 城区 | 中心 | 118,000 | 37 | finance, heritage |
| 02 | 铸币广场区 | Mint Square District | Muntplein | 城区 | 北 | 126,000 | 39 | finance, government |
| 03 | 老码头区 | Old Quay District | Oudekade | 城区 | 东 | 126,000 | 39 | port, commerce |
| 04 | 行会坊区 | Guild Quarter District | Gildewiek | 城区 | 南 | 126,000 | 39 | residential, commerce |
| 05 | 索尔特科格县 | Soltkoog County | Soltkoog | 县 | 东 | 118,000 | 2,350 | salt, agriculture |
| 06 | 梅韦斯特兰德县 | Möwestrand County | Möwestrand | 县 | 南 | 126,000 | 2,396 | tourism, fishing |

### 布滕港 Butenhaven（STR-04，580,000 人，3,600 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 外码头区 | Outer Quay District | Butenkade | 城区 | 中心 | 99,000 | 31 | port, logistics |
| 02 | 铁船厂区 | Iron Yard District | Iesenwerf | 城区 | 南 | 99,000 | 31 | shipbuilding, manufacturing |
| 03 | 新坝区 | New Dam District | Niedam | 城区 | 北 | 98,000 | 31 | logistics, residential |
| 04 | 外门区 | Outer Gate District | Butenpoort | 城区 | 东 | 93,000 | 29 | port, trade |
| 05 | 罗布普拉特县 | Robplaat County | Robplaat | 县 | 东 | 93,000 | 1,725 | conservation, fishing |
| 06 | 弗拉斯科格县 | Vlaskoog County | Vlaskoog | 县 | 西 | 98,000 | 1,753 | agriculture |

### 斯万布鲁格 Swaanbrugge（STR-05，500,000 人，4,340 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 天鹅广场区 | Swan Square District | Swaanplein | 城区 | 中心 | 85,000 | 27 | education, heritage |
| 02 | 学堂城墙区 | School Rampart District | Schoolwal | 城区 | 北 | 90,000 | 28 | education, research, ai |
| 03 | 椴运河区 | Linden Canal District | Lindegracht | 城区 | 东 | 85,000 | 27 | residential, commerce |
| 04 | 新花园区 | New Garden District | Nietuin | 城区 | 南 | 80,000 | 25 | robotics, research |
| 05 | 奥特拉县 | Otteraa County | Otteraa | 县 | 西 | 80,000 | 2,117 | conservation, agriculture |
| 06 | 布肯博斯县 | Boekenbos County | Boekenbos | 县 | 北 | 80,000 | 2,116 | forestry, residential |

### 伊森坎普 Iesenkamp（STR-06，430,000 人，5,210 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 高集市区 | High Market District | Hoogemarkt | 城区 | 中心 | 77,000 | 24 | commerce, manufacturing |
| 02 | 铁门区 | Iron Gate District | Iesenpoort | 城区 | 东 | 77,000 | 24 | robotics, manufacturing |
| 03 | 铁路田区 | Rail Camp District | Spoorkamp | 城区 | 南 | 73,000 | 23 | automotive, logistics |
| 04 | 椴广场区 | Linden Square District | Lindeplein | 城区 | 西 | 69,000 | 22 | residential |
| 05 | 哈森费尔德县 | Hasenveld County | Hasenveld | 县 | 北 | 65,000 | 2,536 | agriculture |
| 06 | 斯泰纳县 | Steenaa County | Steenaa | 县 | 南 | 69,000 | 2,581 | agriculture, manufacturing |

### 马尔克斯特德 Markstede（STR-07，380,000 人，3,840 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 边境广场区 | Border Square District | Grensplein | 城区 | 中心 | 91,000 | 41 | commerce, logistics |
| 02 | 铁路坊区 | Rail Quarter District | Spoorwiek | 城区 | 西 | 84,000 | 38 | logistics, manufacturing |
| 03 | 新街区 | New Street District | Niestraat | 城区 | 东 | 76,000 | 35 | residential, battery |
| 04 | 埃尔曾达尔县 | Elzendal County | Elzendal | 县 | 北 | 65,000 | 1,867 | forestry, agriculture |
| 05 | 伊门坎普县 | Immenkamp County | Immenkamp | 县 | 南 | 64,000 | 1,859 | agriculture |

### 叙德港 Süderhaven（STR-08，350,000 人，6,290 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 南码头区 | South Quay District | Süderkade | 城区 | 中心 | 84,000 | 38 | port, logistics |
| 02 | 灯火塔区 | Beacon Tower District | Vuurtoren | 城区 | 东 | 70,000 | 32 | port, wind |
| 03 | 鲱码头区 | Herring Quay District | Heringkade | 城区 | 南 | 70,000 | 32 | fishing, food |
| 04 | 桑德霍弗德县 | Sandhoofd County | Sandhoofd | 县 | 北 | 63,000 | 3,094 | tourism, wind |
| 05 | 赖格穆尔县 | Reigermoer County | Reigermoer | 县 | 西 | 63,000 | 3,094 | conservation, agriculture |

### 弗卢特丹 Vloetdam（STR-09，310,000 人，3,430 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 坝广场区 | Dam Square District | Damplein | 城区 | 中心 | 74,000 | 34 | commerce, hydropower |
| 02 | 闸坊区 | Lock Quarter District | Sluiswiek | 城区 | 东 | 68,000 | 31 | logistics, manufacturing |
| 03 | 上坊区 | Upper Quarter District | Bovenwiek | 城区 | 西 | 62,000 | 28 | residential, datacenter |
| 04 | 沃尔德瓦特尔县 | Woldwater County | Woldwater | 县 | 北 | 53,000 | 1,669 | forestry, hydropower |
| 05 | 斯滕达尔县 | Steendal County | Steendal | 县 | 南 | 53,000 | 1,668 | agriculture, mining |

### 格鲁讷沃尔德 Groenewold（STR-10，280,000 人，5,110 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 绿集市区 | Green Market District | Groenemarkt | 城区 | 中心 | 67,000 | 30 | commerce, agriculture |
| 02 | 谷物院区 | Corn Court District | Korenhof | 城区 | 东 | 62,000 | 28 | trade, food |
| 03 | 花园城区 | Garden Town District | Tuinstad | 城区 | 南 | 56,000 | 25 | residential, research |
| 04 | 艾肯沃尔德县 | Eikenwold County | Eikenwold | 县 | 西 | 48,000 | 2,521 | forestry |
| 05 | 哈森坎普县 | Hasenkamp County | Hasenkamp | 县 | 北 | 47,000 | 2,506 | agriculture |

### 梅伦迪克 Mölendiek（STR-11，270,000 人，7,010 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 磨坊广场区 | Mill Square District | Möleplein | 城区 | 中心 | 65,000 | 30 | commerce, heritage |
| 02 | 堤门区 | Dike Gate District | Diekpoort | 城区 | 东 | 54,000 | 25 | wind, manufacturing |
| 03 | 新围垦地区 | New Polder District | Niekoog | 城区 | 南 | 54,000 | 25 | agriculture, residential |
| 04 | 吕特斯卢伊斯县 | Lüttesluis County | Lüttesluis | 县 | 北 | 49,000 | 3,476 | agriculture |
| 05 | 斯托尔克布鲁克县 | Storkbroek County | Storkbroek | 县 | 西 | 48,000 | 3,454 | agriculture, conservation |

### 布拉克梅尔 Braakmeer（STR-12，260,000 人，6,450 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 湖码头区 | Lake Quay District | Meerkade | 城区 | 中心 | 63,000 | 29 | commerce, tourism |
| 02 | 光工厂区 | Light Works District | Lichtfabriek | 城区 | 北 | 57,000 | 26 | manufacturing, research |
| 03 | 银广场区 | Silver Square District | Sulverplein | 城区 | 东 | 52,000 | 24 | healthcare, manufacturing |
| 04 | 维尔根布鲁克县 | Wilgenbroek County | Wilgenbroek | 县 | 南 | 44,000 | 3,186 | agriculture, conservation |
| 05 | 霍格博斯县 | Hoogebos County | Hoogebos | 县 | 西 | 44,000 | 3,185 | forestry |

### 埃尔曾霍尔斯特 Elzenhorst（STR-13，250,000 人，6,380 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 桤木广场区 | Alder Square District | Elzenplein | 城区 | 中心 | 60,000 | 27 | commerce, manufacturing |
| 02 | 隼原区 | Falcon Field District | Valkenveld | 城区 | 北 | 55,000 | 25 | aerospace, defence, research |
| 03 | 行会街区 | Guild Street District | Gildestraat | 城区 | 南 | 50,000 | 23 | manufacturing, residential |
| 04 | 布肯霍尔斯特县 | Boekenhorst County | Boekenhorst | 县 | 东 | 43,000 | 3,164 | forestry |
| 05 | 吕特阿县 | Lütteaa County | Lütteaa | 县 | 西 | 42,000 | 3,141 | agriculture |

### 维特丁 Witteduun（STR-14，240,000 人，3,440 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 白滩区 | White Strand District | Wittestrand | 城区 | 中心 | 62,000 | 28 | tourism, retail |
| 02 | 沙丘坊区 | Dune Quarter District | Duunwiek | 城区 | 北 | 48,000 | 22 | residential, healthcare |
| 03 | 海花园区 | Sea Garden District | Seetuin | 城区 | 南 | 48,000 | 22 | tourism, residential |
| 04 | 梅韦霍弗德县 | Möwehoofd County | Möwehoofd | 县 | 北 | 41,000 | 1,684 | wind, conservation |
| 05 | 桑德坎普县 | Sandkamp County | Sandkamp | 县 | 西 | 41,000 | 1,684 | agriculture |

### 诺德科格 Noordkoog（STR-15，230,000 人，2,980 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 北广场区 | North Square District | Noordplein | 城区 | 中心 | 60,000 | 27 | commerce, dairy |
| 02 | 盐码头区 | Salt Quay District | Soltkade | 城区 | 东 | 46,000 | 21 | salt, port |
| 03 | 堤村区 | Dike Village District | Diekdorp | 城区 | 南 | 46,000 | 21 | residential, agriculture |
| 04 | 格罗特科格县 | Grootekoog County | Grootekoog | 县 | 北 | 39,000 | 1,456 | agriculture, dairy |
| 05 | 罗布斯特兰德县 | Robstrand County | Robstrand | 县 | 东 | 39,000 | 1,455 | conservation, tourism |

### 斯滕堡 Steenborg（STR-16，220,000 人，11,310 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 石广场区 | Stone Square District | Steenplein | 城区 | 中心 | 57,000 | 26 | commerce, manufacturing |
| 02 | 城墙门区 | Rampart Gate District | Walpoort | 城区 | 北 | 49,000 | 22 | defence |
| 03 | 工厂谷区 | Works Dale District | Fabriekdal | 城区 | 南 | 40,000 | 18 | manufacturing |
| 04 | 斯瓦尔特霍尔斯特县 | Swartehorst County | Swartehorst | 县 | 西 | 37,000 | 5,622 | mining, forestry |
| 05 | 罗德费尔德县 | Roodeveld County | Roodeveld | 县 | 东 | 37,000 | 5,622 | agriculture |

### 林德布鲁克 Lindebroek（STR-17，210,000 人，5,600 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 椴集市区 | Linden Market District | Lindemarkt | 城区 | 中心 | 54,000 | 25 | commerce, food |
| 02 | 工厂运河区 | Works Canal District | Fabriekgracht | 城区 | 东 | 46,000 | 21 | food, pharma |
| 03 | 老闸区 | Old Lock District | Oudesluis | 城区 | 南 | 38,000 | 17 | food, residential |
| 04 | 科伦布鲁克县 | Korenbroek County | Korenbroek | 县 | 北 | 36,000 | 2,769 | agriculture |
| 05 | 埃尔曾博斯县 | Elzenbos County | Elzenbos | 县 | 西 | 36,000 | 2,768 | forestry, agriculture |

### 罗德克利弗 Roodeklif（STR-18，180,000 人，3,280 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 红码头区 | Red Quay District | Roodekade | 城区 | 中心 | 61,000 | 28 | port, fishing |
| 02 | 锚城墙区 | Anchor Rampart District | Ankerwal | 城区 | 北 | 47,000 | 21 | defence, enforcement |
| 03 | 克利弗多尔普县 | Klifdorp County | Klifdorp | 县 | 南 | 36,000 | 1,616 | fishing, tourism |
| 04 | 赫林巴艾县 | Heringbaai County | Heringbaai | 县 | 北 | 36,000 | 1,615 | fishing |

### 海德坎普 Heidekamp（STR-19，170,000 人，9,390 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 荒原广场区 | Heath Square District | Heideplein | 城区 | 中心 | 58,000 | 26 | commerce, solar |
| 02 | 射手田区 | Marksman Camp District | Schutterkamp | 城区 | 东 | 41,000 | 19 | defence |
| 03 | 索讷费尔德县 | Sonneveld County | Sonneveld | 县 | 南 | 36,000 | 4,692 | solar, agriculture |
| 04 | 伊门海德县 | Immenheide County | Immenheide | 县 | 西 | 35,000 | 4,653 | agriculture, conservation |

### 博芬瓦特尔 Bovenwater（STR-20，150,000 人，3,290 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 上码头区 | Upper Quay District | Bovenkade | 城区 | 中心 | 54,000 | 25 | tourism, conference |
| 02 | 湖院区 | Lake Court District | Meerhof | 城区 | 北 | 36,000 | 16 | datacenter, conference |
| 03 | 沃尔德赫弗尔县 | Woldhövel County | Woldhövel | 县 | 东 | 30,000 | 1,625 | forestry |
| 04 | 奥特巴艾县 | Otterbaai County | Otterbaai | 县 | 西 | 30,000 | 1,624 | conservation, tourism |

### 雷冯托尔 Revontor（REV-01，860,000 人，6,070 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 议庭广场区 | Moot Square District | Käräjväli | 城区 | 中心 | 138,000 | 43 | government, heritage |
| 02 | 黄金议事堂区 | Golden Hall District | Kultakoda | 城区 | 东 | 155,000 | 48 | finance, commerce |
| 03 | 联盟公园区 | Union Park District | Liitpuist | 城区 | 北 | 129,000 | 40 | government, conference |
| 04 | 上岸区 | Upper Shore District | Ylärand | 城区 | 西 | 146,000 | 46 | residential, education |
| 05 | 库斯梅克县 | Kuusmäk County | Kuusmäk | 县 | 南 | 146,000 | 2,947 | residential, forestry |
| 06 | 瓦巴努尔姆县 | Vabanurm County | Vabanurm | 县 | 北 | 146,000 | 2,946 | dairy, agriculture |

### 库尔达西尔德 Kuldasild（REV-02，680,000 人，9,120 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 金桥区 | Gold Bridge District | Kuldesild | 城区 | 中心 | 109,000 | 34 | finance, commerce |
| 02 | 商议事堂区 | Trade Hall District | Kaupkoda | 城区 | 北 | 122,000 | 38 | finance, trade |
| 03 | 银街区 | Silver Street District | Hobekat | 城区 | 西 | 116,000 | 36 | finance, luxury |
| 04 | 东集市区 | East Market District | Itätor | 城区 | 东 | 115,000 | 36 | residential, commerce |
| 05 | 塔米拉克斯县 | Tammilaks County | Tammilaks | 县 | 南 | 109,000 | 4,488 | agriculture, residential |
| 06 | 阿拉约吉县 | Alajogi County | Alajogi | 县 | 东 | 109,000 | 4,488 | hydropower, agriculture |

### 凯洛瓦尔 Kellovaar（REV-03，540,000 人，4,530 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 钟集市区 | Clock Market District | Kellotor | 城区 | 中心 | 92,000 | 29 | manufacturing, heritage |
| 02 | 铁匠巷区 | Smith Lane District | Seppekuja | 城区 | 北 | 97,000 | 30 | manufacturing |
| 03 | 星塔区 | Star Tower District | Tähtitorn | 城区 | 东 | 87,000 | 27 | research, education |
| 04 | 新丘区 | New Hill District | Uusmäk | 城区 | 南 | 92,000 | 29 | residential, manufacturing |
| 05 | 皮赫拉拉克斯县 | Pihlalaks County | Pihlalaks | 县 | 西 | 86,000 | 2,208 | dairy, agriculture |
| 06 | 基维塞尔格县 | Kiviselg County | Kiviselg | 县 | 北 | 86,000 | 2,207 | forestry, ski |

### 罗胡拉克斯 Rohulaks（REV-04，490,000 人，4,590 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 药草集市区 | Herb Market District | Rohutor | 城区 | 中心 | 98,000 | 31 | pharma, commerce |
| 02 | 泉工厂区 | Spring Works District | Alliktehas | 城区 | 北 | 93,000 | 29 | pharma, manufacturing |
| 03 | 学院岸区 | Academy Shore District | Koolrand | 城区 | 东 | 83,000 | 26 | education, research |
| 04 | 老花园区 | Old Garden District | Vanaaed | 城区 | 南 | 69,000 | 22 | residential, heritage |
| 05 | 马尔亚拉克斯县 | Marjalaks County | Marjalaks | 县 | 西 | 74,000 | 2,246 | agriculture, forestry |
| 06 | 卢米塞尔格县 | Lumiselg County | Lumiselg | 县 | 南 | 73,000 | 2,236 | ski, forestry |

### 拉胡林 Rahulinn（REV-05，420,000 人，4,360 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 和平广场区 | Peace Square District | Rahuväli | 城区 | 中心 | 80,000 | 25 | government, heritage |
| 02 | 湖公园区 | Lake Park District | Järvepuist | 城区 | 南 | 80,000 | 25 | residential, tourism |
| 03 | 新议事堂区 | New Hall District | Uuskoda | 城区 | 东 | 71,000 | 22 | pharma, finance |
| 04 | 议庭丘区 | Moot Hill District | Käräjmäk | 城区 | 北 | 63,000 | 20 | government, education |
| 05 | 科伊武内姆县 | Koivunem County | Koivunem | 县 | 西 | 63,000 | 2,134 | forestry, tourism |
| 06 | 皮特凯佩尔德县 | Pitkepeld County | Pitkepeld | 县 | 北 | 63,000 | 2,134 | agriculture, dairy |

### 图利阿利克 Tuliallik（REV-06，330,000 人，10,210 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 火集市区 | Fire Market District | Tulitor | 城区 | 中心 | 79,000 | 36 | commerce, geothermal |
| 02 | 热泉区 | Hot Spring District | Kuumallik | 城区 | 北 | 73,000 | 33 | geothermal, tourism |
| 03 | 花园谷区 | Garden Valley District | Aedlaks | 城区 | 南 | 66,000 | 30 | greenhouse, food |
| 04 | 穆斯泰基维县 | Mustekivi County | Mustekivi | 县 | 北 | 56,000 | 5,056 | geothermal, conservation |
| 05 | 波罗塞尔格县 | Poroselg County | Poroselg | 县 | 东 | 56,000 | 5,055 | pastoral, datacenter |

### 波希萨塔姆 Pohisatam（REV-07，290,000 人，14,250 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 北集市区 | North Market District | Pohitor | 城区 | 中心 | 70,000 | 32 | commerce, port |
| 02 | 冰港区 | Ice Harbour District | Jääsatam | 城区 | 北 | 64,000 | 29 | port, logistics |
| 03 | 渔夫巷区 | Fisher Lane District | Kalurkuja | 城区 | 西 | 58,000 | 26 | fishing, food |
| 04 | 屈尔梅拉海县 | Kylmelahe County | Kylmelahe | 县 | 东 | 49,000 | 7,082 | fishing, defence |
| 05 | 通图尔兰德县 | Tunturrand County | Tunturrand | 县 | 南 | 49,000 | 7,081 | pastoral, wind |

### 伊达兰德 Idarand（REV-08，260,000 人，9,630 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 东港区 | East Harbour District | Itäsatam | 城区 | 中心 | 63,000 | 29 | port, commerce |
| 02 | 药草工厂区 | Herb Works District | Rohutehas | 城区 | 北 | 57,000 | 26 | pharma, manufacturing |
| 03 | 议事堂岬区 | Hall Cape District | Kodanem | 城区 | 南 | 52,000 | 24 | conference, tourism |
| 04 | 基维利夫县 | Kiviliiv County | Kiviliiv | 县 | 北 | 44,000 | 4,776 | fishing |
| 05 | 希尔韦索县 | Hirvesoo County | Hirvesoo | 县 | 西 | 44,000 | 4,775 | forestry, conservation |

### 基维拉克斯 Kivilaks（REV-09，250,000 人，12,900 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 石集市区 | Stone Market District | Kivitor | 城区 | 中心 | 60,000 | 27 | commerce, mining |
| 02 | 电厂坝区 | Power Dam District | Voimpada | 城区 | 北 | 50,000 | 23 | hydropower |
| 03 | 城墙丘区 | Rampart Hill District | Vallemäk | 城区 | 西 | 50,000 | 23 | defence |
| 04 | 叙韦拉克斯县 | Syvälaks County | Syvälaks | 县 | 东 | 45,000 | 6,414 | mining, forestry |
| 05 | 科特凯塞尔格县 | Kotkeselg County | Kotkeselg | 县 | 南 | 45,000 | 6,413 | defence, conservation |

### 科伊武拉克斯 Koivulaks（REV-10，240,000 人，10,810 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 桦集市区 | Birch Market District | Koivutor | 城区 | 中心 | 58,000 | 26 | commerce, ski |
| 02 | 坝岸区 | Dam Shore District | Padarand | 城区 | 北 | 48,000 | 22 | hydropower |
| 03 | 雪公园区 | Snow Park District | Lumipuist | 城区 | 西 | 48,000 | 22 | ski, tourism |
| 04 | 库斯瓦尔县 | Kuusvaar County | Kuusvaar | 县 | 东 | 43,000 | 5,370 | forestry |
| 05 | 于莱努尔姆县 | Ylänurm County | Ylänurm | 县 | 南 | 43,000 | 5,370 | dairy, pastoral |

### 卡克斯耶尔夫 Kaksjärv（REV-11，200,000 人，7,850 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 双桥区 | Twin Bridge District | Kakssild | 城区 | 中心 | 48,000 | 22 | commerce, manufacturing |
| 02 | 铁匠岸区 | Smith Shore District | Sepperand | 城区 | 北 | 44,000 | 20 | manufacturing |
| 03 | 老磨坊区 | Old Mill District | Vanamyll | 城区 | 南 | 40,000 | 18 | food, dairy |
| 04 | 豪格耶尔夫县 | Haugjärv County | Haugjärv | 县 | 东 | 34,000 | 3,895 | fishing, tourism |
| 05 | 彭梅茨县 | Pienmets County | Pienmets | 县 | 西 | 34,000 | 3,895 | forestry, dairy |

### 苏西冯 Susivuon（REV-12，180,000 人，7,130 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 狼港区 | Wolf Harbour District | Susisatam | 城区 | 中心 | 61,000 | 28 | fishing, port |
| 02 | 电厂峡湾区 | Power Fjord District | Voimvuon | 城区 | 东 | 47,000 | 21 | hydropower |
| 03 | 许尔耶卡里县 | Hyljekari County | Hyljekari | 县 | 西 | 36,000 | 3,541 | fishing |
| 04 | 耶塞尔格县 | Jääselg County | Jääselg | 县 | 南 | 36,000 | 3,540 | conservation, tourism |

### 耶内姆 Jäänem（REV-13，150,000 人，8,290 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 风集市区 | Wind Market District | Tuultor | 城区 | 中心 | 51,000 | 23 | wind, commerce |
| 02 | 灯塔岸区 | Beacon Shore District | Majakrand | 城区 | 北 | 36,000 | 16 | defence, fishing |
| 03 | 波罗兰德县 | Pororand County | Pororand | 县 | 西 | 32,000 | 4,145 | pastoral |
| 04 | 卡莫斯内姆县 | Kaamosnem County | Kaamosnem | 县 | 东 | 31,000 | 4,106 | conservation, research |

### 波罗通图尔 Porotuntur（REV-14，110,000 人，10,260 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 驯鹿集市区 | Reindeer Market District | Porotor | 城区 | 中心 | 40,000 | 18 | commerce, pastoral |
| 02 | 极光丘区 | Aurora Hill District | Revonmäk | 城区 | 北 | 24,000 | 11 | tourism, research |
| 03 | 凯沃斯通图尔县 | Kaivostuntur County | Kaivostuntur | 县 | 东 | 23,000 | 5,116 | mining |
| 04 | 苏尔通图尔县 | Suurtuntur County | Suurtuntur | 县 | 西 | 23,000 | 5,115 | pastoral, conservation |

### 赫尔托格斯港 Hertogshaven（VLK-01，1,350,000 人，3,460 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 公爵院区 | Duke Court District | Hertogshof | 城区 | 中心 | 162,000 | 36 | government, heritage |
| 02 | 船交易所区 | Ship Exchange District | Schipbeurs | 城区 | 东 | 203,000 | 45 | finance, trade |
| 03 | 锚码头区 | Anchor Quay District | Ankerkade | 城区 | 北 | 216,000 | 48 | port, logistics |
| 04 | 金街区 | Golden Street District | Goldenstraat | 城区 | 西 | 203,000 | 45 | finance, luxury |
| 05 | 新门区 | New Gate District | Niepoort | 城区 | 南 | 202,000 | 45 | residential, commerce |
| 06 | 德鲁芬达尔县 | Druvendal County | Druvendal | 县 | 西 | 175,000 | 1,602 | wine, residential |
| 07 | 法尔肯赫弗尔县 | Valkenhövel County | Valkenhövel | 县 | 南 | 189,000 | 1,639 | residential, tourism |

### 索讷丁 Sonneduun（VLK-02，620,000 人，3,910 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 太阳滩区 | Sun Strand District | Sonnestrand | 城区 | 中心 | 106,000 | 33 | tourism, entertainment |
| 02 | 光院区 | Light Court District | Lichthof | 城区 | 北 | 112,000 | 35 | media, entertainment |
| 03 | 星街区 | Star Street District | Sterrenstraat | 城区 | 东 | 105,000 | 33 | media, luxury |
| 04 | 新沙丘区 | New Dune District | Nieduun | 城区 | 南 | 105,000 | 33 | residential, digital |
| 05 | 罗森坎普县 | Rosenkamp County | Rosenkamp | 县 | 东 | 93,000 | 1,870 | agriculture, residential |
| 06 | 梅韦克利弗县 | Möweklif County | Möweklif | 县 | 北 | 99,000 | 1,906 | tourism, conservation |

### 安克维克 Ankerwiek（VLK-03，480,000 人，3,740 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 锚广场区 | Anchor Square District | Ankerplein | 城区 | 中心 | 86,000 | 27 | port, commerce |
| 02 | 大船厂区 | Great Yard District | Grootewerf | 城区 | 北 | 86,000 | 27 | shipbuilding, manufacturing |
| 03 | 海码头区 | Sea Quay District | Seekade | 城区 | 东 | 82,000 | 26 | cruise, tourism |
| 04 | 长街区 | Long Street District | Langestraat | 城区 | 南 | 77,000 | 24 | residential, retail |
| 05 | 菲斯多尔普县 | Visdorp County | Visdorp | 县 | 北 | 72,000 | 1,800 | fishing |
| 06 | 艾肯达尔县 | Eikendal County | Eikendal | 县 | 西 | 77,000 | 1,836 | agriculture, forestry |

### 尼维克 Niewiek（VLK-04，430,000 人，3,640 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 新广场区 | New Square District | Nieplein | 城区 | 中心 | 77,000 | 24 | commerce, digital |
| 02 | 学堂花园区 | School Garden District | Schooltuin | 城区 | 北 | 77,000 | 24 | education, digital |
| 03 | 钟广场区 | Bell Square District | Klokplein | 城区 | 东 | 73,000 | 23 | entertainment, media |
| 04 | 中院区 | Middle Court District | Middenhof | 城区 | 南 | 69,000 | 22 | residential |
| 05 | 维尔根达尔县 | Wilgendal County | Wilgendal | 县 | 西 | 65,000 | 1,758 | agriculture |
| 06 | 哈森赫弗尔县 | Hasenhövel County | Hasenhövel | 县 | 南 | 69,000 | 1,789 | agriculture, tourism |

### 斯特伦胡克 Sterrenhoek（VLK-05，320,000 人，3,570 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 星码头区 | Star Quay District | Sterrenkade | 城区 | 中心 | 77,000 | 35 | aerospace, commerce |
| 02 | 灯火原区 | Beacon Field District | Vuurveld | 城区 | 南 | 71,000 | 32 | aerospace, satellite |
| 03 | 月坊区 | Moon Quarter District | Maanwiek | 城区 | 北 | 64,000 | 29 | residential, research |
| 04 | 法尔肯克利弗县 | Valkenklif County | Valkenklif | 县 | 东 | 54,000 | 1,737 | conservation, aerospace |
| 05 | 桑德多尔普县 | Sanddorp County | Sanddorp | 县 | 西 | 54,000 | 1,737 | fishing, tourism |

### 格拉弗布鲁格 Graafbrugge（VLK-06，260,000 人，4,790 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 伯爵广场区 | Count Square District | Graafplein | 城区 | 中心 | 63,000 | 29 | commerce, heritage |
| 02 | 边境门区 | Border Gate District | Grenspoort | 城区 | 北 | 57,000 | 26 | logistics, retail |
| 03 | 集市坊区 | Market Quarter District | Marktwiek | 城区 | 南 | 52,000 | 24 | retail, residential |
| 04 | 布肯达尔县 | Boekendal County | Boekendal | 县 | 东 | 44,000 | 2,356 | forestry, agriculture |
| 05 | 弗拉斯坎普县 | Vlaskamp County | Vlaskamp | 县 | 西 | 44,000 | 2,355 | agriculture |

### 罗森霍弗 Rosenhove（VLK-07，240,000 人，3,270 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 玫瑰交易所区 | Rose Exchange District | Rosenbeurs | 城区 | 中心 | 57,000 | 26 | trade, commerce |
| 02 | 花园坊区 | Garden Quarter District | Tuinwiek | 城区 | 东 | 53,000 | 24 | greenhouse, agriculture |
| 03 | 太阳院区 | Sun Court District | Sonnehof | 城区 | 南 | 48,000 | 22 | healthcare, residential |
| 04 | 伊门达尔县 | Immendal County | Immendal | 县 | 北 | 41,000 | 1,599 | agriculture |
| 05 | 林德赫弗尔县 | Lindehövel County | Lindehövel | 县 | 西 | 41,000 | 1,599 | agriculture, tourism |

### 德鲁芬贝格 Druvenberg（VLK-08，210,000 人，5,120 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 葡萄集市区 | Vine Market District | Druvenmarkt | 城区 | 中心 | 50,000 | 23 | wine, commerce |
| 02 | 老塔区 | Old Tower District | Oudetoren | 城区 | 北 | 42,000 | 19 | heritage, tourism |
| 03 | 太阳田区 | Sun Camp District | Sonnekamp | 城区 | 南 | 42,000 | 19 | wine, tourism |
| 04 | 戈尔登达尔县 | Goldendal County | Goldendal | 县 | 东 | 38,000 | 2,530 | wine, agriculture |
| 05 | 斯滕赫弗尔县 | Steenhövel County | Steenhövel | 县 | 西 | 38,000 | 2,529 | wine, orchard |

### 韦斯特丁 Westerduun（VLK-09，190,000 人，5,040 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 西滩区 | West Strand District | Westerstrand | 城区 | 中心 | 65,000 | 30 | tourism, retail |
| 02 | 沙丘村区 | Dune Village District | Duundorp | 城区 | 北 | 45,000 | 20 | residential, wind |
| 03 | 霍格丁县 | Hoogeduun County | Hoogeduun | 县 | 南 | 40,000 | 2,495 | conservation, tourism |
| 04 | 罗布巴艾县 | Robbaai County | Robbaai | 县 | 北 | 40,000 | 2,495 | fishing, conservation |

### 菲尔胡克 Vuurhoek（VLK-10，180,000 人，4,160 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 灯火广场区 | Beacon Square District | Vuurplein | 城区 | 中心 | 61,000 | 28 | tourism, commerce |
| 02 | 南滩区 | South Strand District | Süderstrand | 城区 | 东 | 43,000 | 20 | tourism, fishing |
| 03 | 赫林多尔普县 | Heringdorp County | Heringdorp | 县 | 西 | 38,000 | 2,056 | fishing |
| 04 | 克利弗霍弗德县 | Klifhoofd County | Klifhoofd | 县 | 南 | 38,000 | 2,056 | conservation, tourism |

### 比斯霍普斯沃尔德 Bisschopswold（VLK-11，150,000 人，3,770 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 主教院区 | Bishop Court District | Bisschopshof | 城区 | 中心 | 51,000 | 23 | heritage, pilgrimage |
| 02 | 钟街区 | Bell Street District | Klokstraat | 城区 | 南 | 36,000 | 16 | commerce, food |
| 03 | 格鲁讷霍尔斯特县 | Groenehorst County | Groenehorst | 县 | 北 | 32,000 | 1,874 | forestry |
| 04 | 斯托尔克达尔县 | Storkdal County | Storkdal | 县 | 东 | 31,000 | 1,857 | agriculture, dairy |

### 利赫托格 Lichtoog（VLK-12，70,000 人，530 km²）

| 序号 | 中文名 | 英文名 | 原文 | 类别 | 方向 | 人口 | 面积 km² | 产业 |
|--:|:--|:--|:--|:--|:--|--:|--:|:--|
| 01 | 光码头区 | Light Quay District | Lichtkade | 城区 | 中心 | 25,000 | 11 | port, satellite |
| 02 | 塔村区 | Tower Village District | Torendorp | 城区 | 北 | 17,000 | 8 | research, satellite |
| 03 | 斯瓦诺格县 | Swaanoog County | Swaanoog | 县 | 南 | 14,000 | 256 | conservation |
| 04 | 梅韦普拉特县 | Möweplaat County | Möweplaat | 县 | 西 | 14,000 | 255 | conservation, fishing |
