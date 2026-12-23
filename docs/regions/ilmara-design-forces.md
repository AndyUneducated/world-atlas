# 伊尔马拉岛设计稿 · 武装力量、勋章、争端

[总稿](ilmara-design.md)的一部分。部队名片规则见 [military.md](../military.md)。

## 一、原则

- **引擎规则不变**：每支部队属于一个国家（`state`），上级必须是同一国家的部队，司令部、防区、驻地都在本国。所以联盟部队在数据里**按司令部所在国分成几棵树**，每棵树的根是一个 L0，名字都以「联盟」开头（英文以 Union 开头）。例如联盟联合舰队的司令部在韦拉马的西尼拉海，它和它的全部下属都登记在韦拉马；驻在斯特罗姆兰红崖的第 3 舰队在作战上听联合舰队的，在数据里是斯特罗姆兰的一个 L0，简介里写明隶属关系。
- 各国名片的 `nation.military.forces` 列出司令部在本国的联盟部队（L0）和本国自己的部队，与部队名片一一对应。
- **番号全联盟连续、兄弟齐全**：舰队第 1–3；旅第 1–7（西部军 1–3，东部军 4–7）；营、支队、中队取「上级番号 + 序号」（第 11、12 营属第 1 旅），每个上级至少两个；联队第 1–4（空军）、第 1–2（海航、无人机，各成序列）；团按兵种各成序列（特种作战团 1–3、防空反导团 1–3、后勤团 1–3、陆战团 1–3、野战医院团 1–2）。没有孤零零的「第 1」。
- **军衔全联盟一套**（2019 年条约附件），写在每个联盟 L0 上（陆、空、航天、网络用陆上序列，舰队用海上序列）；指挥官和参谋可以是任何成员国的公民，名片上写国籍。四国自己的卫队、海岸警卫队沿用同一套军衔；只有雷冯的邦联民兵军有自己的序列（平时没有将军）。
- 伊尔马拉四国**不加入**「军事强国」名单（`POWERS`）：L2 满 5,000 人才往下分，所以旅、联队下面只到营、中队。
- 兵力：联盟联合部队现役 105,300 人，四国自己的部队现役 35,100 人；共 147 张部队名片（L0 23、L1 84、L2 40）。下属合计都在上级兵力的 70–90% 之间，1,000 人以上的 L0、L1 都有下属（程序已核对）。
- 防区（`zone`）建议：西部军、东部军各以所在国全境为一级防区，旅以下不设；舰队以沿岸城市为防区（第 1 舰队：梅里内姆以南的西海岸各市；第 2 舰队：西尼拉海以北；第 3 舰队：斯特罗姆兰沿岸各市）；各国海岸警卫区队和后备防卫区以城市划二级防区；防空反导团各以雷冯的两三个州为防区；其余司令部、学院、特种部队不设防区。

## 二、编制表

缩进表示上下级。HQ 是司令部所在城市。指挥官国籍一栏只对联盟部队的 L0 作了规定，其余由写名片的人按「四国都有」分配。

### 登记在韦拉马的部队（57 张）

| # | 级 | 中文名 | 英文名 | 类别 | HQ | 兵力 | 说明 |
|--:|:--|:--|:--|:--|:--|--:|:--|
| 1 | L0 | 联盟联合总参谋部 | Union Joint General Staff | command | 联盟区 | 6,200 | 指挥官：韦拉马（现任总参谋长） |
| 2 | L1 | 　联盟联合作战司令部 | Union Joint Operations Command | command | 联盟区 | 900 |  |
| 3 | L1 | 　联盟军事情报局 | Union Military Intelligence Service | other | 联盟区 | 700 |  |
| 4 | L1 | 　联盟联合后勤司令部 | Union Joint Logistics Command | command | 拉亚林 | 3,200 |  |
| 5 | L2 | 　　联盟第1后勤团 | Union 1st Logistics Regiment | regiment | 拉亚林 | 900 |  |
| 6 | L2 | 　　联盟第2后勤团 | Union 2nd Logistics Regiment | regiment | 洛纳萨塔姆 | 900 |  |
| 7 | L2 | 　　联盟第3后勤团 | Union 3rd Logistics Regiment | regiment | 科尔米科斯克 | 850 |  |
| 8 | L1 | 　联盟军事学院 | Union Military Academy | other | 库宁梅克 | 600 |  |
| 9 | L0 | 联盟联合舰队 | Union Joint Fleet | fleet | 西尼拉海 | 37,000 | 指挥官：韦拉马 |
| 10 | L1 | 　联盟第1舰队 | Union 1st Fleet | fleet | 西尼拉海 | 9,000 |  |
| 11 | L2 | 　　联盟第11驱逐舰支队 | Union 11th Destroyer Flotilla | flotilla | 西尼拉海 | 2,600 |  |
| 12 | L2 | 　　联盟第12护卫舰支队 | Union 12th Frigate Flotilla | flotilla | 西尼拉海 | 2,400 |  |
| 13 | L2 | 　　联盟第13补给支队 | Union 13th Replenishment Flotilla | flotilla | 劳达萨塔姆 | 2,100 |  |
| 14 | L1 | 　联盟第2舰队 | Union 2nd Fleet | fleet | 许尔耶兰德 | 6,800 |  |
| 15 | L2 | 　　联盟第21护卫舰支队 | Union 21st Frigate Flotilla | flotilla | 许尔耶兰德 | 2,200 |  |
| 16 | L2 | 　　联盟第22反潜支队 | Union 22nd Anti-Submarine Flotilla | flotilla | 许尔耶兰德 | 1,900 |  |
| 17 | L2 | 　　联盟第23破冰巡逻支队 | Union 23rd Icebreaking Patrol Flotilla | flotilla | 卡拉冯 | 1,400 |  |
| 18 | L1 | 　联盟潜艇部队 | Union Submarine Force | flotilla | 劳达萨塔姆 | 3,400 |  |
| 19 | L2 | 　　联盟第1潜艇支队 | Union 1st Submarine Flotilla | flotilla | 劳达萨塔姆 | 1,500 |  |
| 20 | L2 | 　　联盟第2潜艇支队 | Union 2nd Submarine Flotilla | flotilla | 劳达萨塔姆 | 1,300 |  |
| 21 | L1 | 　联盟海军航空兵 | Union Naval Aviation | air_command | 梅里内姆 | 4,000 |  |
| 22 | L2 | 　　联盟第1海航联队 | Union 1st Naval Air Wing | regiment | 梅里内姆 | 1,700 |  |
| 23 | L2 | 　　联盟第2海航联队 | Union 2nd Naval Air Wing | regiment | 许尔耶兰德 | 1,500 |  |
| 24 | L1 | 　联盟海军陆战队 | Union Marine Corps | brigade | 瓦纳萨塔姆 | 5,000 |  |
| 25 | L2 | 　　联盟第1陆战团 | Union 1st Marine Regiment | regiment | 瓦纳萨塔姆 | 1,400 |  |
| 26 | L2 | 　　联盟第2陆战团 | Union 2nd Marine Regiment | regiment | 洛希科斯克 | 1,400 |  |
| 27 | L2 | 　　联盟第3陆战团 | Union 3rd Marine Regiment | regiment | 卡里萨尔 | 1,300 |  |
| 28 | L1 | 　联盟舰队基地司令部 | Union Fleet Bases Command | command | 西尼拉海 | 3,600 |  |
| 29 | L2 | 　　西尼拉海基地守备队 | Sinilahe Base Garrison | garrison | 西尼拉海 | 1,500 |  |
| 30 | L2 | 　　劳达萨塔姆基地守备队 | Raudasatam Base Garrison | garrison | 劳达萨塔姆 | 1,300 |  |
| 31 | L0 | 联盟特种作战司令部 | Union Special Operations Command | special | 卡斯基梅克 | 3,000 | 指挥官：法尔肯诺德 |
| 32 | L1 | 　联盟第1特种作战团 | Union 1st Special Operations Regiment | special | 卡斯基梅克 | 850 |  |
| 33 | L1 | 　联盟第2特种作战团 | Union 2nd Special Operations Regiment | special | 耶拉克斯 | 800 |  |
| 34 | L1 | 　联盟第3特种作战团 | Union 3rd Special Operations Regiment | special | 梅里内姆 | 800 |  |
| 35 | L0 | 联盟西部军 | Union Western Army | army | 库宁梅克 | 9,500 | 指挥官：雷冯籍志愿军官 |
| 36 | L1 | 　联盟第1山地旅 | Union 1st Mountain Brigade | brigade | 耶拉克斯 | 2,400 |  |
| 37 | L2 | 　　联盟第11山地营 | Union 11th Mountain Battalion | battalion | 耶拉克斯 | 900 |  |
| 38 | L2 | 　　联盟第12山地营 | Union 12th Mountain Battalion | battalion | 波希拉克斯 | 900 |  |
| 39 | L1 | 　联盟第2机械化旅 | Union 2nd Mechanised Brigade | brigade | 库宁梅克 | 2,500 |  |
| 40 | L2 | 　　联盟第21机械化营 | Union 21st Mechanised Battalion | battalion | 库宁梅克 | 950 |  |
| 41 | L2 | 　　联盟第22机械化营 | Union 22nd Mechanised Battalion | battalion | 塔米西尔德 | 950 |  |
| 42 | L1 | 　联盟第3海岸防御旅 | Union 3rd Coastal Defence Brigade | brigade | 泰赫蒂冯 | 2,300 |  |
| 43 | L2 | 　　联盟第31岸防营 | Union 31st Coastal Defence Battalion | battalion | 泰赫蒂冯 | 850 |  |
| 44 | L2 | 　　联盟第32岸防营 | Union 32nd Coastal Defence Battalion | battalion | 基维兰德 | 850 |  |
| 45 | L0 | 王家卫队 | Royal Guard | guard | 海尔米林 | 2,600 |  |
| 46 | L1 | 　近卫掷弹兵营 | Guards Grenadier Battalion | battalion | 海尔米林 | 800 |  |
| 47 | L1 | 　近卫骑兵营 | Guards Cavalry Battalion | battalion | 海尔米林 | 600 |  |
| 48 | L1 | 　王家军乐仪仗营 | Royal Band and Colour Battalion | battalion | 库宁梅克 | 500 |  |
| 49 | L0 | 王国海岸警卫队 | Coast Guard of the Realm | coast_guard | 梅里内姆 | 4,800 |  |
| 50 | L1 | 　北海岸警卫区队 | Northern Coast Guard District | flotilla | 卡拉冯 | 950 |  |
| 51 | L1 | 　中海岸警卫区队 | Central Coast Guard District | flotilla | 梅里内姆 | 980 |  |
| 52 | L1 | 　南海岸警卫区队 | Southern Coast Guard District | flotilla | 洛纳萨塔姆 | 950 |  |
| 53 | L1 | 　海岸警卫航空队 | Coast Guard Air Wing | other | 卡斯基梅克 | 700 |  |
| 54 | L0 | 王国乡土防卫军 | Home Defence Force of the Realm | militia | 库宁梅克 | 3,200 |  |
| 55 | L1 | 　峡湾防卫区 | Fjord Defence District | district | 海尔米林 | 900 |  |
| 56 | L1 | 　湖区防卫区 | Lakeland Defence District | district | 耶尔韦林 | 800 |  |
| 57 | L1 | 　东南防卫区 | South-Eastern Defence District | district | 塔米西尔德 | 800 |  |

### 登记在斯特罗姆兰的部队（38 张）

| # | 级 | 中文名 | 英文名 | 类别 | HQ | 兵力 | 说明 |
|--:|:--|:--|:--|:--|:--|--:|:--|
| 58 | L0 | 联盟东部军 | Union Eastern Army | army | 斯滕堡 | 12,500 | 指挥官：斯特罗姆兰 |
| 59 | L1 | 　联盟第4装甲旅 | Union 4th Armoured Brigade | brigade | 斯滕堡 | 2,500 |  |
| 60 | L2 | 　　联盟第41装甲营 | Union 41st Armoured Battalion | battalion | 斯滕堡 | 950 |  |
| 61 | L2 | 　　联盟第42装甲营 | Union 42nd Armoured Battalion | battalion | 海德坎普 | 950 |  |
| 62 | L1 | 　联盟第5机械化旅 | Union 5th Mechanised Brigade | brigade | 伊森坎普 | 2,500 |  |
| 63 | L2 | 　　联盟第51机械化营 | Union 51st Mechanised Battalion | battalion | 伊森坎普 | 950 |  |
| 64 | L2 | 　　联盟第52机械化营 | Union 52nd Mechanised Battalion | battalion | 马尔克斯特德 | 950 |  |
| 65 | L1 | 　联盟第6机械化旅 | Union 6th Mechanised Brigade | brigade | 林德布鲁克 | 2,450 |  |
| 66 | L2 | 　　联盟第61机械化营 | Union 61st Mechanised Battalion | battalion | 林德布鲁克 | 950 |  |
| 67 | L2 | 　　联盟第62机械化营 | Union 62nd Mechanised Battalion | battalion | 梅伦迪克 | 900 |  |
| 68 | L1 | 　联盟第7炮兵导弹旅 | Union 7th Artillery and Missile Brigade | brigade | 海德坎普 | 2,100 |  |
| 69 | L2 | 　　联盟第71火箭炮营 | Union 71st Rocket Artillery Battalion | battalion | 海德坎普 | 800 |  |
| 70 | L2 | 　　联盟第72导弹营 | Union 72nd Missile Battalion | battalion | 格鲁讷沃尔德 | 800 |  |
| 71 | L0 | 联盟网络与无人系统司令部 | Union Cyber and Unmanned Systems Command | command | 斯万布鲁格 | 6,400 | 指挥官：斯特罗姆兰 |
| 72 | L1 | 　联盟网络防御中心 | Union Cyber Defence Centre | other | 斯万布鲁格 | 950 |  |
| 73 | L1 | 　联盟电磁战团 | Union Electronic Warfare Regiment | regiment | 利赫特费尔德 | 900 |  |
| 74 | L1 | 　联盟第1无人机联队 | Union 1st Unmanned Air Wing | regiment | 埃尔曾霍尔斯特 | 980 |  |
| 75 | L1 | 　联盟第2无人机联队 | Union 2nd Unmanned Air Wing | regiment | 布拉克梅尔 | 950 |  |
| 76 | L1 | 　联盟无人艇联队 | Union Unmanned Surface Vessel Wing | flotilla | 叙德港 | 850 |  |
| 77 | L1 | 　联盟人工智能作战实验室 | Union AI Warfare Laboratory | other | 斯万布鲁格 | 450 |  |
| 78 | L0 | 联盟第3舰队 | Union 3rd Fleet | fleet | 罗德克利弗 | 5,600 | 指挥官：韦拉马 |
| 79 | L1 | 　联盟第31巡逻舰支队 | Union 31st Patrol Flotilla | flotilla | 罗德克利弗 | 950 |  |
| 80 | L1 | 　联盟第32扫雷支队 | Union 32nd Mine Countermeasures Flotilla | flotilla | 布滕港 | 900 |  |
| 81 | L1 | 　联盟第33导弹艇支队 | Union 33rd Missile Boat Flotilla | flotilla | 叙德港 | 900 |  |
| 82 | L1 | 　红崖基地守备队 | Roodeklif Base Garrison | garrison | 罗德克利弗 | 950 |  |
| 83 | L1 | 　布滕港基地守备队 | Butenhaven Base Garrison | garrison | 布滕港 | 800 |  |
| 84 | L0 | 共和国卫队 | Republican Guard | guard | 奥斯特蒙德 | 1,800 |  |
| 85 | L1 | 　议会警卫营 | Parliament Guard Battalion | battalion | 奥斯特蒙德 | 700 |  |
| 86 | L1 | 　总统府仪仗营 | Presidential Colour Battalion | battalion | 奥斯特蒙德 | 650 |  |
| 87 | L0 | 共和国海岸警卫队 | Coast Guard of the Republic | coast_guard | 罗德克利弗 | 4,000 |  |
| 88 | L1 | 　河口警卫区队 | Estuary Coast Guard District | flotilla | 布滕港 | 950 |  |
| 89 | L1 | 　东岸警卫区队 | East Coast Guard District | flotilla | 罗德克利弗 | 950 |  |
| 90 | L1 | 　南岸警卫区队 | South Coast Guard District | flotilla | 叙德港 | 900 |  |
| 91 | L1 | 　共和国海岸警卫航空队 | Republic's Coast Guard Air Wing | other | 诺德科格 | 600 |  |
| 92 | L0 | 共和国后备军 | Reserve Army of the Republic | militia | 奥斯特蒙德 | 2,800 |  |
| 93 | L1 | 　河口后备区 | Estuary Reserve District | district | 奥斯特蒙德 | 800 |  |
| 94 | L1 | 　平原后备区 | Plains Reserve District | district | 伊森坎普 | 750 |  |
| 95 | L1 | 　南部后备区 | Southern Reserve District | district | 斯滕堡 | 750 |  |

### 登记在雷冯的部队（24 张）

| # | 级 | 中文名 | 英文名 | 类别 | HQ | 兵力 | 说明 |
|--:|:--|:--|:--|:--|:--|--:|:--|
| 96 | L0 | 联盟联合防空反导司令部 | Union Joint Air and Missile Defence Command | command | 基维拉克斯 | 6,000 | 指挥官：雷冯 |
| 97 | L1 | 　联盟第1防空反导团 | Union 1st Air and Missile Defence Regiment | regiment | 基维拉克斯 | 980 |  |
| 98 | L1 | 　联盟第2防空反导团 | Union 2nd Air and Missile Defence Regiment | regiment | 伊达兰德 | 950 |  |
| 99 | L1 | 　联盟第3防空反导团 | Union 3rd Air and Missile Defence Regiment | regiment | 图利阿利克 | 950 |  |
| 100 | L1 | 　联盟预警雷达团 | Union Early Warning Radar Regiment | regiment | 耶内姆 | 900 |  |
| 101 | L1 | 　联盟防空指挥中心 | Union Air Defence Operations Centre | command | 基维拉克斯 | 700 |  |
| 102 | L0 | 联盟军医与救援司令部 | Union Medical and Rescue Command | command | 罗胡拉克斯 | 3,600 | 指挥官：雷冯 |
| 103 | L1 | 　联盟第1野战医院团 | Union 1st Field Hospital Regiment | regiment | 罗胡拉克斯 | 900 |  |
| 104 | L1 | 　联盟第2野战医院团 | Union 2nd Field Hospital Regiment | regiment | 凯洛瓦尔 | 850 |  |
| 105 | L1 | 　联盟灾害救援团 | Union Disaster Relief Regiment | regiment | 科伊武拉克斯 | 800 |  |
| 106 | L1 | 　联盟军医学院 | Union Military Medical College | other | 罗胡拉克斯 | 400 |  |
| 107 | L0 | 邦联民兵军 | Militia Army of the Confederation | armed_forces | 雷冯托尔 | 8,600 |  |
| 108 | L1 | 　第1州防旅 | 1st Cantonal Defence Brigade | brigade | 罗胡拉克斯 | 950 |  |
| 109 | L1 | 　第2州防旅 | 2nd Cantonal Defence Brigade | brigade | 凯洛瓦尔 | 950 |  |
| 110 | L1 | 　第3州防旅 | 3rd Cantonal Defence Brigade | brigade | 图利阿利克 | 950 |  |
| 111 | L1 | 　第4州防旅 | 4th Cantonal Defence Brigade | brigade | 库尔达西尔德 | 950 |  |
| 112 | L1 | 　国家堡垒守备队 | National Redoubt Garrison | garrison | 基维拉克斯 | 900 |  |
| 113 | L1 | 　邦联航空队 | Air Corps of the Confederation | air_command | 雷冯托尔 | 900 |  |
| 114 | L1 | 　山地与极地作战学校 | Mountain and Arctic Warfare School | other | 科伊武拉克斯 | 500 |  |
| 115 | L0 | 州卫队 | Cantonal Guard | guard | 雷冯托尔 | 600 |  |
| 116 | L0 | 邦联湖海警卫队 | Lake and Coast Guard of the Confederation | coast_guard | 波希萨塔姆 | 1,500 |  |
| 117 | L1 | 　邦联北岸警卫队 | Confederation's Northern Shore Guard | flotilla | 波希萨塔姆 | 600 |  |
| 118 | L1 | 　邦联东岸警卫队 | Confederation's Eastern Shore Guard | flotilla | 伊达兰德 | 350 |  |
| 119 | L1 | 　邦联湖区警卫队 | Confederation's Lakes Guard | flotilla | 拉胡林 | 300 |  |

### 登记在法尔肯诺德的部队（28 张）

| # | 级 | 中文名 | 英文名 | 类别 | HQ | 兵力 | 说明 |
|--:|:--|:--|:--|:--|:--|--:|:--|
| 120 | L0 | 联盟空军 | Union Air Force | service | 尼维克 | 11,500 | 指挥官：斯特罗姆兰 |
| 121 | L1 | 　联盟第1战斗机联队 | Union 1st Fighter Wing | air_command | 尼维克 | 2,350 |  |
| 122 | L2 | 　　联盟第11战斗机中队 | Union 11th Fighter Squadron | other | 尼维克 | 900 |  |
| 123 | L2 | 　　联盟第12战斗机中队 | Union 12th Fighter Squadron | other | 德鲁芬贝格 | 900 |  |
| 124 | L1 | 　联盟第2战斗机联队 | Union 2nd Fighter Wing | air_command | 格拉弗布鲁格 | 2,350 |  |
| 125 | L2 | 　　联盟第21战斗机中队 | Union 21st Fighter Squadron | other | 格拉弗布鲁格 | 900 |  |
| 126 | L2 | 　　联盟第22战斗机中队 | Union 22nd Fighter Squadron | other | 比斯霍普斯沃尔德 | 900 |  |
| 127 | L1 | 　联盟第3无人作战飞机联队 | Union 3rd Unmanned Combat Air Wing | air_command | 罗森霍弗 | 2,100 |  |
| 128 | L2 | 　　联盟第31无人作战飞机中队 | Union 31st Unmanned Combat Air Squadron | other | 罗森霍弗 | 800 |  |
| 129 | L2 | 　　联盟第32无人作战飞机中队 | Union 32nd Unmanned Combat Air Squadron | other | 韦斯特丁 | 800 |  |
| 130 | L1 | 　联盟第4运输加油联队 | Union 4th Transport and Tanker Wing | air_command | 安克维克 | 2,350 |  |
| 131 | L2 | 　　联盟第41运输机中队 | Union 41st Transport Squadron | other | 安克维克 | 900 |  |
| 132 | L2 | 　　联盟第42加油机中队 | Union 42nd Tanker Squadron | other | 赫尔托格斯港 | 900 |  |
| 133 | L0 | 联盟航天司令部 | Union Space Command | command | 斯特伦胡克 | 4,000 | 指挥官：法尔肯诺德 |
| 134 | L1 | 　联盟发射与靶场团 | Union Launch and Range Regiment | regiment | 斯特伦胡克 | 950 |  |
| 135 | L1 | 　联盟卫星运行团 | Union Satellite Operations Regiment | regiment | 斯特伦胡克 | 900 |  |
| 136 | L1 | 　联盟太空监视团 | Union Space Surveillance Regiment | regiment | 利赫托格 | 700 |  |
| 137 | L1 | 　联盟导航与通信团 | Union Navigation and Communications Regiment | regiment | 菲尔胡克 | 700 |  |
| 138 | L0 | 大公卫队 | Grand Ducal Guard | guard | 赫尔托格斯港 | 1,400 |  |
| 139 | L1 | 　近卫步兵营 | Guards Infantry Battalion | battalion | 赫尔托格斯港 | 700 |  |
| 140 | L1 | 　近卫骑兵中队 | Guards Cavalry Squadron | other | 赫尔托格斯港 | 300 |  |
| 141 | L0 | 大公国海岸警卫队 | Coast Guard of the Grand Duchy | coast_guard | 安克维克 | 2,600 |  |
| 142 | L1 | 　大公国东岸警卫队 | Grand Duchy's East Coast Guard | flotilla | 安克维克 | 800 |  |
| 143 | L1 | 　大公国西岸警卫队 | Grand Duchy's West Coast Guard | flotilla | 索讷丁 | 700 |  |
| 144 | L1 | 　海岸救援航空队 | Coast Rescue Air Wing | other | 菲尔胡克 | 500 |  |
| 145 | L0 | 大公国志愿后备队 | Volunteer Reserve of the Grand Duchy | militia | 赫尔托格斯港 | 1,200 |  |
| 146 | L1 | 　北区后备营 | Northern Reserve Battalion | battalion | 格拉弗布鲁格 | 450 |  |
| 147 | L1 | 　南区后备营 | Southern Reserve Battalion | battalion | 斯特伦胡克 | 450 |  |

说明：
- 联盟联合总参谋部的 6,200 人含机关、作战、情报、后勤、学院；它不指挥各国自己的卫队和后备军，后者战时才由理事会一致决定交给它。
- 联盟第 3 舰队、联盟东部军、联盟空军等在作战上都听联合总参谋部的；「登记在哪国」只决定名片挂在哪里、司令部和驻地画在哪里。
- 设在雷冯的两个司令部符合中立议定书：防空反导和军医救援。联合部队里的雷冯籍军人约 4,000 人，都是志愿的，按议定书可以去岛外执行人道和观察任务。
- 岛外任务（写进有关部队的简介）：安巴罗维和分队约 400 人，出自联盟海军陆战队第 2 陆战团和联盟第 2 野战医院团；下谷停火线观察员约 150 人，出自联盟军医与救援司令部和联盟军事情报局。
- 装备（写 `equipment` 时用）：舰队有两艘直升机航母改的无人机母舰、12 艘驱逐舰和护卫舰、6 艘常规潜艇和一批无人潜航器；陆军是轮式和履带混编、每个营带一个无人战斗车连；空军约 90 架有人战斗机和 140 架无人作战飞机；航天司令部运营导航、通信、侦察三个星座，用「信天翁」可重复使用火箭补网；防空反导用陆基拦截弹和高能激光。没有核武器。

## 三、军衔和军服

- **联盟陆上序列**（陆、空、航天、网络、特种、防空、军医）：列兵 Private、上等兵 Lance Corporal、下士 Corporal、中士 Sergeant、上士 Staff Sergeant、军士长 Sergeant Major、准尉 Warrant Officer、少尉 Second Lieutenant、中尉 Lieutenant、上尉 Captain、少校 Major、中校 Lieutenant Colonel、上校 Colonel、准将 Brigadier General、少将 Major General、中将 Lieutenant General、上将 General。
- **联盟海上序列**（联合舰队、第 3 舰队、各国海岸警卫队）：水兵 Seaman、上等水兵 Leading Seaman、下士 Petty Officer Third Class、中士 Petty Officer Second Class、上士 Petty Officer First Class、军士长 Chief Petty Officer、准尉 Warrant Officer、少尉 Ensign、中尉 Sub-Lieutenant、上尉 Lieutenant、少校 Lieutenant Commander、中校 Commander、上校 Captain、准将 Commodore、少将 Rear Admiral、中将 Vice Admiral、上将 Admiral。
- **雷冯邦联民兵军**：新兵 Recruit、士兵 Soldier、上等兵 Lance Corporal、下士 Corporal、中士 Sergeant、上士 Sergeant Major、准尉 Adjutant、少尉 Lieutenant、中尉 First Lieutenant、上尉 Captain、少校 Major、中校 Lieutenant Colonel、上校 Colonel、旅指挥官 Brigadier、师指挥官 Divisional Commander、军团指挥官 Corps Commander；平时最高是军团指挥官（民兵军总监），「将军」只在战时由议会选出一人，上一位是 1939 年。
- 上将全联盟只有四到五人：总参谋长、舰队司令、空军司令，有时加东部军或西部军司令。小国的卫队最高到上校。
- **军服**（`uniform`，每个 L0 写一套，`prompt` 用英文）：
  - 联盟陆上：深灰绿常服，立领改翻领，左臂盟徽臂章（蓝底金环白星），右臂是本人国籍的小国旗；贝雷帽，兵种色帽徽底（步兵绿、装甲黑、炮兵红、网络紫、军医白、航天深蓝、空军天蓝）。
  - 联盟海上：藏青双排扣，金色袖环，白顶大檐帽，帽徽是锚和四弧环。
  - 王家卫队：深蓝上衣、白色武装带、熊皮帽换成白色海雕羽饰的筒帽。共和国卫队：青绿上衣、砖红领章、无羽饰的平顶帽。大公卫队：绛红上衣、黑裤金绦、隼羽帽。雷冯州卫队：十四州各穿本州的旧式民兵服，在联邦宫前轮流站岗。
  - 雷冯民兵军：灰色野战服，不佩勋表（没有勋章），只有射击和滑雪技能章。
- **徽标**（`world/registry/insignia.yaml`）：联盟部队共用一种外形（圆章，外圈写英文部队名，蓝底金环），四国各登记一条，`symbol` 用盟徽；各国自己的部队另用本国符号（珍珠王冠、波纹、举手、金隼）。若一国只能登记一种传统，就用盟徽外形，本国部队在 `avoid` 之外按类别取图案。

## 四、勋章和奖章（25 种）

写进 `world/people/orders/`：四国各一个文件；联盟的八种没有「国家」可挂，建议放进韦拉马的文件并标 `issuer: bloc:ilmara`（需要给勋章加一个可选的颁发者字段；这一项工作区里还没有）。设立年份不早于颁发者：联盟的不早于 2012（海上救生奖章 2008 年由共同体的海事安全署设立，2012 年转为联盟奖章）。

| 颁发者 | 中文名 | 英文名 | 类别 | 设立 | 说明 |
|:--|:--|:--|:--|:--|:--|
| 联盟 | 四桨勋章 | Order of the Four Oars | order | 2012 | 联盟最高勋位，分大十字、司令、骑士三等；授予对联盟有殊勋的本国和外国人，每年不超过十二人 |
| 联盟 | 联盟功绩勋章 | Union Order of Merit | order | 2013 | 文职和公共服务，分三等 |
| 联盟 | 联盟科学与技艺勋章 | Union Order of Science and Craft | order | 2020 | 科研、工程、艺术；聚变、芯片、航天的工程师多得此章 |
| 联盟 | 联盟英勇十字 | Union Cross of Valour | medal | 2019 | 联合部队的最高战时和险情勇敢奖章 |
| 联盟 | 联合服役奖章 | Joint Service Medal | medal | 2019 | 在联合部队服役满八年；另有十六年、二十四年饰条 |
| 联盟 | 和平使命奖章 | Peace Mission Medal | medal | 2022 | 参加岛外维和、观察、人道任务满 90 天；饰条写任务地（安巴罗、下谷） |
| 联盟 | 海上救生奖章 | Union Sea Rescue Medal | medal | 2008 | 海上救援，军民都授；最早由海事安全署颁发 |
| 联盟 | 条约纪念章 | Treaty Commemorative Medal | medal | 2012 | 授予 2012 年条约的谈判人员和首届议员，不再颁发 |
| 韦拉马 | 珍珠王冠勋章 | Order of the Pearl Crown | order | 1712 | 王国最高勋位，五等；君主亲授 |
| 韦拉马 | 海神勋章 | Order of Vellamo | order | 1803 | 海军和航海功勋，三等 |
| 韦拉马 | 峡湾十字 | Fjord Cross | medal | 1849 | 勇敢奖章，堤坝战争后设立，授予军人和救生员 |
| 韦拉马 | 王家功绩奖章 | Royal Medal of Merit | medal | 1905 | 文职和地方服务，金银两级 |
| 韦拉马 | 造船师奖章 | Shipwright's Medal | medal | 1931 | 造船和海洋工程的工匠与工程师 |
| 斯特罗姆兰 | 斯特罗姆兰共和国勋章 | Order of the Republic of Stroomland | order | 1850 | 共和国唯一的勋位，不分等，在世者不超过一百人 |
| 斯特罗姆兰 | 堤坝十字 | Dike Cross | medal | 1849 | 为公共安全冒生命危险者；最初授予 1849 年守堤的人，如今多授抗洪和救灾 |
| 斯特罗姆兰 | 弗卢特功绩章 | Vloet Medal of Merit | medal | 1922 | 文职、教育、公共服务 |
| 斯特罗姆兰 | 发明家奖章 | Inventor's Medal | medal | 1968 | 工程和科学发明；半导体界视为最高荣誉 |
| 雷冯 | 邦联感谢章 | Confederation's Token of Thanks | medal | 1921 | 邦联宪法禁止公民接受勋位，这是议会能给的最高表示，一枚素面银章 |
| 雷冯 | 山地救援奖章 | Mountain Rescue Medal | medal | 1934 | 山地、雪崩和冻原救援 |
| 雷冯 | 民兵长期服役章 | Militia Long Service Badge | medal | 1898 | 民兵军复训满二十年 |
| 雷冯 | 中立服务章 | Neutral Service Medal | medal | 1953 | 在国外从事调停、观察、红十字和野战医院工作 |
| 法尔肯诺德 | 金隼勋章 | Order of the Golden Falcon | order | 1571 | 大公国最高勋位，四等；大公亲授 |
| 法尔肯诺德 | 大公功绩十字 | Grand Ducal Cross of Merit | medal | 1868 | 文武通用，金银铜三级 |
| 法尔肯诺德 | 星角奖章 | Sterrenhoek Medal | medal | 2036 | 航天发射和飞行任务，首次回收成功那年设立 |
| 法尔肯诺德 | 艺术与影像勋章 | Order of Arts and the Moving Image | order | 1997 | 电影、游戏、音乐；世界上第一个把游戏设计师列入授勋范围的勋位 |

集体勋章（`honours`）：联盟第 2 陆战团、联盟第 2 野战医院团有和平使命奖章；王家卫队有珍珠王冠勋章；共和国卫队有堤坝十字（1849 年守堤的市民卫队是它的前身）。

## 五、冲突和争端

岛上 1849 年以后没有战争。下面十条里，第 1、2 条适合做冲突名片（`world/conflicts.yaml`），其余写进名片正文；「怎么用」一栏说明。状态除交战中、停火、冻结、已结束外，工作区里已加了 `dispute`（争端），鳕鱼之冬用它；第 3、4、9 条也可以各做一张「争端」名片，由用户定。

| # | 中文名 | 英文名 | 时间 | 状态 | 各方 | 内容 | 怎么用 |
|--:|:--|:--|:--|:--|:--|:--|:--|
| 1 | 堤坝战争 | Dike War | 1846–1849 | 已结束 | 韦拉马王国（王军）对斯特罗姆兰起义军 | 东部「河口王领」反对王室加税和征兵而起义，决开南堤淹没王军的进路；1849 年 3 月 9 日《格拉弗布鲁格和约》承认共和国。死亡约 11,000 人（王军 4,200，起义军和平民 6,800）。战场：奥斯特蒙德、马尔克斯特德、斯滕堡、格拉弗布鲁格。法尔肯诺德调停并主持和会，雷冯中立 | **做成冲突名片**（`status` 已结束），两国的 `nation.wars` 各列一条；调停方法尔肯诺德单列一方 |
| 2 | 鳕鱼之冬 | Cod Winter | 2047– | 冻结（对峙，无交火） | 韦拉马渔船队和王国海岸警卫队对斯特罗姆兰拖网船队和共和国海岸警卫队；雷冯、法尔肯诺德在理事会两边要价 | 联盟渔业署把鳕鱼总捕捞量砍掉四成，并按「历史捕捞量」分配（韦拉马 46%、斯特罗姆兰 24%、雷冯 18%、法尔肯诺德 12%）。斯特罗姆兰要求按人口分。2047 年 11 月两国渔船在卡里海峡外互割渔网，两国海岸警卫队对峙九天，一艘共和国渔船倾覆，两名船员死亡。至今每年冬季渔汛两国警卫船各沿一条「临时线」巡航 | **做成冲突名片**（`status: dispute`）；参与部队是两国自己的海岸警卫队（联盟部队不介入，联合舰队奉命留港） |
| 3 | 芯片补贴战 | Chip Subsidy War | 2038– | 争端 | 斯特罗姆兰对韦拉马，执委会夹在中间 | 共和国投资局给利赫特费尔德的晶圆厂十年 900 亿马克补贴；韦拉马用主权基金在卡斯基梅克和泰赫蒂冯扶持功率半导体和超导芯片；雷冯各州以免税吸引仪器芯片设计公司。执委会的国家补贴审查三次裁定三次被理事会推翻。联盟法院 2049 年受理「韦拉马诉斯特罗姆兰」 | 写进联盟、两国和利赫特费尔德的名片正文；不做冲突名片 |
| 4 | 双标准之争 | War of the Two Standards | 2044– | 争端 | 韦拉马、雷冯（M7 标准）对斯特罗姆兰、法尔肯诺德（L7 标准） | 第七代通信：韦拉马电信业主推把海缆、卫星、地面网合一的 M7（Meri-7），斯特罗姆兰的芯片业主推 L7（LichtNet 7）。标准研究院投票 2 比 2。结果全岛两套基站，手机都是双模，国界上会掉线几秒，联盟区两套都装 | 写进正文；可以做成两个组织（标准联盟）的名片 |
| 5 | 总部税战 | Headquarters Tax War | 2035– | 争端 | 法尔肯诺德、雷冯（低税）对斯特罗姆兰、韦拉马（高税） | 大公国公司税 9%，库尔达西尔德州 8%，王国 21%，共和国 19%。十年里约 340 家公司把注册地迁到南方和北方。两大国要联盟最低税率 15%，税收须一致同意，两小国否决。雷冯的税收保留 2050 年到期，重谈是今年理事会的头号议题 | 写进正文 |
| 6 | 人工智能署选址之争 | Siting of the Union AI Office | 2049– | 争端 | 斯万布鲁格（斯特罗姆兰）、卡斯基梅克（韦拉马）、尼维克（法尔肯诺德）三个候选 | 新设的联盟人工智能署（约 900 人）放在哪里。选址须一致同意。斯特罗姆兰说人工智能本来就在它那里；韦拉马说共和国已经有中央银行、海关、标准院；大公国愿意出地出钱。雷冯的条件是换取税收保留延期 | 写进正文；联盟区的建筑清单里留一块「人工智能署筹备处」不必做 |
| 7 | 发射份额之争 | Launch Share Dispute | 2041– | 争端 | 法尔肯诺德（星角发射场）对韦拉马（海上发射平台） | 联盟的政府载荷按公约六成须从星角发射。韦拉马的海洋工程公司造出海上发射回收平台「海星号」（Meritähti），要求份额；斯特罗姆兰（造发动机）两边下注。2048 年一次海上回收失败后暂时搁置 | 写进正文 |
| 8 | 预算摊款之争 | Budget Shares Dispute | 2049 | 争端 | 净出资国（雷冯、法尔肯诺德、斯特罗姆兰）对净受益国（韦拉马的北部和内陆） | 联盟预算约占生产总值的 2.1%，按国民收入摊。团结基金的最大受益地区是韦拉马北岸和内陆、雷冯的冻原州。2049 年预算拖了五个月才通过，其间联盟机关按上年十二分之一拨款 | 写进正文 |
| 9 | 雷冯退盟公决 | Revon Exit Referendum | 2050–2051 | 进行中 | 中立行动和人民党一部对联邦委员会多数 | 「中立倡议」2050 年 4 月交出 13.8 万个签名（需要 10 万），要求退出联盟、恢复完全中立；公决定在 2051 年 3 月 8 日，需要选民和州的双重多数。民调赞成 44%、反对 47%。若通过，联盟法院、投资银行、药品管理局和两个联盟司令部都要搬家 | 写进正文和雷冯的名片；可做成组织（中立行动协会）和政党的名片 |
| 10 | 王冠岬地位之争 | Crown Point Question | 2016– | 争端 | 真韦拉马人党对联盟区 | 主权派认为 2016 年规约没有经过全民公决，要求收回王冠岬或至少让王国警察进入；联邦派反过来要联盟区成为第五个成员。女王从不表态 | 写进联盟区和海尔米林的名片 |

堤坝战争的油画描述（`painting`）：a breached sea dike at dawn in early spring, grey floodwater pouring across flat farmland, a line of royal infantry in dark blue coats halted on the dry crown of the dike, burghers' militia with muskets and spades on a brick windmill mound in the distance, low cloud and wet light。

每国内部的联邦派与主权派（已写进四国的政党表）：韦拉马的自由联邦党对真韦拉马人党，斯特罗姆兰的进步自由党、河口劳动党对共和主权党，雷冯的社会民主党对人民党和中立行动，法尔肯诺德的自由党对主权与传统。在联盟议会里分别归自由联邦党团和主权国家同盟。
