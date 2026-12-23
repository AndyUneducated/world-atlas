# 伊尔马拉岛设计稿 · 两种语言

[总稿](ilmara-design.md)的一部分。两种新语言：**哈尔维语**（Halvic，标签 `art-x-halvic`，西部和北部）和**梅斯克语**（Meersk，标签 `art-x-meersk`，东部和南部）。本文件的词表和音译表就是生成城市表、区县表所用的那一份（程序见总稿第九节），写数据的人照表构词、照表音译，不要另造规则。

登记位置见 [adding-a-region.md](../adding-a-region.md) 第 2 节的八处；`world/economy.yaml` 的 `languages_more` 在末尾加 `art-x-halvic, art-x-meersk`（顺序不能动前面的）。界面缩写：「哈」「梅」。两种语言都用拉丁字母。联盟的工作语言是这两种加英语；联盟机关的名字两种语言各写一个。

## 一、哈尔维语（芬兰语、爱沙尼亚语风格）

### 语音和拼写

- 元音八个：a e i o u ä ö y（y 是圆唇前元音，同芬兰语）；长元音双写（aa、uu、ää）；二合元音 ai、ei、oi、ui、au、uo、ie、äi。**没有元音和谐的硬规则**（这是和芬兰语的区别，接近爱沙尼亚语）。
- 辅音十三个：p t k、b d g（只在词中或词尾，是弱化的 p t k）、m n、l r、s、h、v、j（读 y）。**没有 f、c、q、w、x、z**，也没有 sh、ch；词首不出现辅音丛（借词除外，如 kroon「王冠」、piisp「主教」）。
- 双辅音是长辅音：kk、ll、nn、pp、ss、tt、mm。
- **词尾脱落**是它的标志：许多词比芬兰语少一个尾元音，以辅音结尾（linn、järv、mäk、satam、vuon、rand、sild、mets）。所以地名看上去像「芬兰语去掉尾巴」，这是有意的，也避免与真实芬兰地名重名。
- 重音永远在第一个音节。
- 变格只在名片里用到两种：属格 -n（Ilmaran Liit「伊尔马拉的联盟」、Revonin Liit）和复数 -t/-et（Karisaaret「卡里群岛」、Kuuravuoret）。

### 构词

- 地名是**修饰词 + 通名**连写：Helmi-linn「珍珠堡」、Tähti-vuon「星峡湾」、Vana-satam「老港」、Kolmi-kosk「三急流」。
- **连接元音**：前一部分以两个辅音字母结尾、后一部分以辅音开头时，中间加 -e-：Järv-e-linn、Hirv-e-mets、Sepp-e-kyl、Kurg-e-soo、Mänd-e-vaar。数词 kaks 例外（Kaksjärv、Kakssild）。少数老地名用 -a-（Raud-a-satam、Kuld-a-sild、Kult-a-peld），不再能产。
- 数词：yks 一、kaks 二、kolmi 三、neli 四（格言 Neli airo, yks laiv「四桨一舟」，airo 是桨）。
- 表「某某之地」的后缀：-la（Kurgela「鹤乡」、人名里很多）、-maa「国、地」（Vellamaa、Tulimaa）、-ste（只用于姓氏）。
- 街道：名字 + kat「街」、tee「路」、kuja「巷」、väli「广场」、puist「公园」、sild「桥」、rand「岸、滨路」。例：Kuninkat「国王街」、Rahuväli「和平广场」、Koivukuja「桦巷」。
- 机关：-koda「议事堂、院」、käräj「议庭」（古代的露天民会，今指议会和法庭）、liit「联盟、同盟」、piir「区」、maakond「州」（雷冯）、lään「郡」（韦拉马的历史大区）。

### 词表（129 个，括号里是英文意译时用的词）

- **地形**（24）：saar 岛（Island）、nem 岬（Cape）、lahe 湾（Bay）、vuon 峡湾（Fjord）、järv 湖（Lake）、jogi 河（River）、kosk 急流（Rapids）、mäk 丘（Hill）、vaar 岭（Fell）、vuor 山（Mountain）、tuntur 冻原（Tundra）、laks 谷（Valley）、soo 沼（Marsh）、mets 林（Forest）、rand 岸（Shore）、nurm 草场（Meadow）、peld 田（Field）、kalju 岩（Rock）、liiv 沙（Sand）、allik 泉（Spring）、salm 海峡（Strait）、kari 礁（Skerry）、selg 脊（Ridge）、suu 河口（Mouth）。
- **自然**（11）：lumi 雪（Snow）、jää 冰（Ice）、tuli 火（Fire）、tuul 风（Wind）、meri 海（Sea）、aalto 浪（Wave）、kaamos 极夜（Polarnight）、revon 极光（Aurora）、halla 霜（Frost）、kuura 雾凇（Rime）、taivas 天（Sky）。
- **聚落和建筑**（30）：linn 堡（Castle）、kyl 村（Village）、satam 港（Harbour）、sild 桥（Bridge）、tor 集市（Market）、kirik 教堂（Church）、torn 塔（Tower）、myll 磨坊（Mill）、sepp 铁匠（Smith）、laiv 船（Ship）、telak 船坞（Dock）、ankur 锚（Anchor）、majak 灯塔（Beacon）、kool 学院（Academy）、kaup 商（Trade）、tehas 工厂（Works）、puist 公园（Park）、aed 花园（Garden）、vall 城墙（Rampart）、väli 广场（Square）、kat 街（Street）、tee 路（Road）、kuja 巷（Lane）、kodu 家园（Home）、koda 议事堂（Hall）、rata 铁路（Rail）、lento 机场（Air）、kaivos 矿（Mine）、pada 坝（Dam）、voim 电厂（Power）。
- **修饰词**（28）：uus 新（New）、vana 老（Old）、suur 大（Great）、pien 小（Little）、ylä 上（Upper）、ala 下（Lower）、pohi 北（North）、etel 南（South）、itä 东（East）、läns 西（West）、kesk 中（Middle）、valge 白（White）、must 黑（Black）、puna 红（Red）、sini 蓝（Blue）、viher 绿（Green）、kuld 金（Gold）、hobe 银（Silver）、raud 铁（Iron）、kivi 石（Stone）、pitk 长（Long）、syvä 深（Deep）、kylm 寒（Cold）、kuum 热（Hot）、kaks 双（Twin）、kolmi 三（Three）、raja 边境（Border）、vaba 自由（Free）。
- **动植物**（21）：kala 鱼（Fish）、lohi 鲑（Salmon）、hylje 海豹（Seal）、hirv 驼鹿（Elk）、karu 熊（Bear）、kotk 鹰（Eagle）、jousen 天鹅（Swan）、kurg 鹤（Crane）、susi 狼（Wolf）、poro 驯鹿（Reindeer）、koivu 桦（Birch）、tammi 橡（Oak）、kuus 云杉（Spruce）、mänd 松（Pine）、pihla 花楸（Rowan）、marja 莓（Berry）、rohu 药草（Herb）、vilja 谷物（Grain）、lepp 桤木（Alder）、haug 梭鱼（Pike）、kajak 海鸥（Gull）。
- **人事和象征**（15）：helmi 珍珠（Pearl）、tähti 星（Star）、kuu 月（Moon）、päiv 日（Sun）、kunin 王（King）、kroon 王冠（Crown）、piisp 主教（Bishop）、kalur 渔夫（Fisher）、liit 联盟（Union）、rahu 和平（Peace）、kello 钟（Clock）、kulta 黄金（Golden）、vellamo 海神（Seagoddess）、ukko 雷神（Thunderer）、käräj 议庭（Moot）。

意译规则：城区、街道、建筑的中文名和英文名按词表意译（Vanalinn → 老堡区 / Old Castle District）；城市、县、姓氏音译。`world/names/streets.yaml` 的 `halvic_words` 从「地形」「自然」「动植物」「人事和象征」四类里取。

### 人名

- 格式：名 + 姓（`form: plain`）。王室成员只用名加序数（海尔维二世 Helvi II）。
- 男名多以辅音或 -o、-i 结尾，女名多以 -a、-e、-i、-u 结尾。
- 男名例：Aarne 阿尔内、Eerik 埃里克、Kalev 卡莱夫、Tauno 陶诺、Urmas 乌尔马斯、Ilmar 伊尔马尔、Juhan 尤汉、Mikk 米克、Rasmus 拉斯穆斯、Toivo 托伊沃、Väino 韦伊诺、Onni 奥尼、Lauri 劳里、Peeter 佩泰尔、Antti 安蒂、Henrik 亨里克、Sulev 苏莱夫、Veikko 韦伊科。
- 女名例：Aino 艾诺、Helvi 海尔维、Maarit 马里特、Sirje 西尔耶、Tuuli 图利、Liisa 利萨、Kaisa 凯萨、Ilme 伊尔梅、Marjut 马尔尤特、Leena 莱纳、Säde 塞德、Kerttu 凯尔图、Eeva 埃瓦、Hilja 希尔亚、Maarja 马尔亚、Riina 里纳、Anneli 阿内利、Vellamo 韦拉莫。
- 姓氏四种构成：① 自然词 + **-nen**（最常见，约四成，西海岸多）；② 自然词 + **-la / -ela**（农庄名，内陆多）；③ 自然词 + **-ste**（雷冯多，源自州民登记）；④ 两个自然词连写（-maa、-vaar、-salm、-rand、-mets、-sild、-mäk、-peld，渔村和山村）。雷冯的老州民家族在姓前带州名（「雷冯托尔的皮赫拉马家」），不写进姓里。
- 姓氏例：Kuuranen 库拉宁、Revonen 雷沃宁、Kotkanen 科特卡宁、Hallanen 哈拉宁、Vuonela 沃内拉、Järvela 耶尔韦拉、Lumiste 卢米斯泰、Meriste 梅里斯泰、Aaltoste 阿尔托斯泰、Tuulimaa 图利马、Pihlamaa 皮赫拉马、Karuvaar 卡鲁瓦尔、Hallasalm 哈拉萨尔姆、Koivurand 科伊武兰德、Sinilahe 西尼拉海、Raudmäk 劳德梅克、Kivisild 基维西尔德、Susimets 苏西梅茨、Tammepeld 塔梅佩尔德、Kurgela 库尔盖拉。
- 避开真实的常见芬兰、爱沙尼亚姓氏原样（Virtanen、Korhonen、Koskela、Tamm、Saar、Aaltonen 等）；名可以用真实的名。
- 年代：1960–80 年代流行短名（Mikk、Tuuli、Kaisa），2000 年后复古（Aino、Väino、Hilja），2030 年后有一批「联盟名」（Liidu、Rahu 作中间名）。宗教：国教会家庭用圣经名的本地形式（Juhan、Peeter、Maarja）。

### 中文音译

先规范化：ä、ö 按 e 行，y（ü）按 y 行；长元音、双辅音按单个；uo 按 o，ie 按 e，ou 按 o；ai、äi 用「艾」行，au 用「奥」行；其余二合元音拆成两个音节。然后按「辅音 + 元音」取字，元音后的 n、m（后面是辅音或词尾）并入前一音节用鼻音行；其余单独的辅音用单字。

| | a | e（ä、ö） | i | o | u | y | an | en | in | on | un | yn | 单独 |
|:--|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| （无） | 阿 | 埃 | 伊 | 奥 | 乌 | 于 | 安 | 恩 | 因 | 翁 | 温 | 云 | — |
| p | 帕 | 佩 | 皮 | 波 | 普 | 皮 | 潘 | 彭 | 平 | 蓬 | 蓬 | 平 | 普 |
| b | 巴 | 贝 | 比 | 博 | 布 | 比 | 班 | 本 | 宾 | 邦 | 本 | 宾 | 布 |
| t | 塔 | 泰 | 蒂 | 托 | 图 | 蒂 | 坦 | 滕 | 廷 | 通 | 通 | 廷 | 特 |
| d | 达 | 德 | 迪 | 多 | 杜 | 迪 | 丹 | 登 | 丁 | 东 | 敦 | 丁 | 德 |
| k | 卡 | 凯 | 基 | 科 | 库 | 屈 | 坎 | 肯 | 金 | 孔 | 昆 | 金 | 克 |
| g | 加 | 盖 | 吉 | 戈 | 古 | 居 | 甘 | 根 | 金 | 贡 | 贡 | 金 | 格 |
| m | 马 | 梅 | 米 | 莫 | 穆 | 米 | 曼 | 门 | 明 | 蒙 | 蒙 | 明 | 姆 |
| n | 纳 | 内 | 尼 | 诺 | 努 | 尼 | 南 | 嫩 | 宁 | 农 | 嫩 | 宁 | 恩 |
| l | 拉 | 莱 | 利 | 洛 | 卢 | 吕 | 兰 | 伦 | 林 | 隆 | 伦 | 林 | 尔 |
| r | 拉 | 雷 | 里 | 罗 | 鲁 | 吕 | 兰 | 伦 | 林 | 龙 | 伦 | 林 | 尔 |
| s | 萨 | 塞 | 西 | 索 | 苏 | 叙 | 桑 | 森 | 辛 | 松 | 孙 | 辛 | 斯 |
| h | 哈 | 海 | 希 | 霍 | 胡 | 许 | 汉 | 亨 | 欣 | 洪 | 洪 | 欣 | 赫 |
| v | 瓦 | 韦 | 维 | 沃 | 武 | 维 | 万 | 文 | 温 | 冯 | 文 | 温 | 夫 |
| j | 亚 | 耶 | 伊 | 约 | 尤 | 于 | 扬 | 延 | 因 | 永 | 云 | 因 | 伊 |

- 「艾」行（ai、äi）：艾 派 拜 泰 代 凯 盖 迈 奈 莱 赖 赛 海 瓦伊 亚伊；「奥」行（au）：奥 保 包 陶 道 考 高 毛 瑙 劳 劳 绍 豪 沃 尧。
- 特例：v + on 写「冯」（vuon 冯、Revon 雷冯）；词尾 ts 写「茨」（mets 梅茨）；姓氏词尾 **-nen 一律写「宁」**（不按表写「嫩」）。人名和地名用同一张表，不为女名另选字。
- 自然地物的通名意译、专名音译：Hopejärv 霍佩湖、Kuuravuor 库拉山脉、Helmivuon 海尔米峡湾、Vuola 沃拉河、Karisaaret 卡里群岛；城市名整体音译（Kaksjärv 卡克斯耶尔夫、Tähtivuon 泰赫蒂冯）。
- 例：Helmilinn 海尔米林、Raudasatam 劳达萨塔姆、Kuninmäk 库宁梅克、Järvelinn 耶尔韦林、Rahulinn 拉胡林、Porotuntur 波罗通图尔。

## 二、梅斯克语（荷兰语、低地德语风格）

### 语音和拼写

- 元音：a e i o u，圆唇前元音 ö、ü（短）和 uu（长，读 ü）；长元音双写（aa、ee、oo），长 i 写 **ie**，/u/ 写 **oe**；二合元音 ei、ou、au。**不用荷兰语的 ij**（写 ie 或 ei），这是它和荷兰语在字面上最明显的区别。
- 辅音：p b t d k g f v w s z h j l r m n，sch（读 s + ch）、ch（软腭擦音）、ng。g 是塞音（低地德语式），不读荷兰语的擦音；v 读 f；w 读 v。词首辅音丛很多：str、sw、sl、sn、sp、st、br、bl、gr、kl、kn、vl、dr、tr、fr。
- 非重读的 e 是弱元音（词尾 -e、-en、-er、-el）；重音一般在词干第一个音节。
- 低地德语的痕迹：nie「新」、lütte「小」、süder「南」、möle「磨坊」、diek「堤」、huus「屋」、iesen「铁」、solt「盐」、immen「蜂」、möwe「鸥」。

### 构词

- 地名是**修饰词 + 通名**连写：Ooster-mond「东河口」、Licht-veld「光原」、Koopmans-borg「商人堡」、Sterren-hoek「星角」。修饰词带自己的连接形式（-e、-en、-s、-er），词表里列的就是这种形式（oude、groote、valken、hertogs、ooster），直接拼接，不再加别的。
- 通名的地区分布：-koog、-diek、-sluis、-moer、-broek 只在东部低地；-duun、-hoek、-oog、-hövel 多在南方半岛；-borg、-stede、-brugge 是老城；-wiek、-kamp、-veld 是新城。
- 街道：名字 + straat「街」、weg「路」、steeg「巷」、plein「广场」、kade「码头、滨路」、gracht「运河街」、singel「环河路」、tuin「花园」。例：Koningstraat、Vredeplein、Lindegracht。
- 机关：raad「议会、委员会」、hof「院、法院」、huus「署、大楼」、bond「联盟」、gewest「大区」（共和国的历史大区）、ambt「区、县」。
- 贵族和介词：van、van der、ter、ten、de 在姓里小写，排序时不算。

### 词表（128 个）

- **地形**（29）：eiland 岛（Island）、oog 屿（Isle）、hoek 角（Corner）、hoofd 岬（Head）、baai 湾（Bay）、meer 湖（Lake）、stroom 河（Stream）、aa 溪（Brook）、berg 山（Hill）、rug 岭（Ridge）、hövel 丘（Knoll）、dal 谷（Dale）、moer 沼（Moor）、broek 泽（Fen）、wold 林（Wold）、bos 树林（Wood）、heide 荒原（Heath）、veld 原（Field）、kamp 田（Camp）、duun 沙丘（Dune）、strand 滩（Strand）、sand 沙（Sand）、klif 崖（Cliff）、monde 河口（Mouth）、koog 围垦地（Polder）、plaat 沙洲（Shoal）、horst 高地（Rise）、water 水（Water）、see 海（Sea）。
- **聚落和建筑**（32）：stad 城（Town）、stede 镇（Stead）、borg 堡（Castle）、dorp 村（Village）、wiek 坊（Quarter）、haven 港（Harbour）、brugge 桥（Bridge）、diek 堤（Dike）、dam 坝（Dam）、sluis 闸（Lock）、kade 码头（Quay）、gracht 运河（Canal）、poort 门（Gate）、kerk 教堂（Church）、markt 集市（Market）、möle 磨坊（Mill）、toren 塔（Tower）、werf 船厂（Yard）、hof 院（Court）、tuin 花园（Garden）、plein 广场（Square）、straat 街（Street）、weg 路（Road）、steeg 巷（Alley）、huus 屋（House）、spoor 铁路（Rail）、fabriek 工厂（Works）、school 学堂（School）、beurs 交易所（Exchange）、wal 城墙（Rampart）、singel 环河（Moat）、vaart 水道（Waterway）。
- **修饰词**（27）：nie 新（New）、oude 老（Old）、groote 大（Great）、lütte 小（Little）、boven 上（Upper）、neder 下（Lower）、noord 北（North）、süder 南（South）、ooster 东（East）、wester 西（West）、midden 中（Middle）、witte 白（White）、swarte 黑（Black）、roode 红（Red）、groene 绿（Green）、blauwe 蓝（Blue）、golden 金（Golden）、sulver 银（Silver）、iesen 铁（Iron）、steen 石（Stone）、solt 盐（Salt）、lange 长（Long）、hooge 高（High）、frie 自由（Free）、buten 外（Outer）、grens 边境（Border）、twee 双（Twin）。
- **动植物**（20）：vis 鱼（Fish）、hering 鲱（Herring）、rob 海豹（Seal）、swaan 天鹅（Swan）、valken 隼（Falcon）、stork 鹳（Stork）、reiger 鹭（Heron）、möwe 鸥（Gull）、eiken 橡（Oak）、linde 椴（Linden）、wilgen 柳（Willow）、boeken 山毛榉（Beech）、elzen 桤木（Alder）、rosen 玫瑰（Rose）、druven 葡萄（Vine）、koren 谷物（Corn）、vlas 亚麻（Flax）、immen 蜂（Bee）、otter 水獭（Otter）、hasen 野兔（Hare）。
- **人事和象征**（20）：sterren 星（Star）、sonne 太阳（Sun）、maan 月（Moon）、licht 光（Light）、vuur 灯火（Beacon）、koning 王（King）、hertogs 公爵（Duke）、graaf 伯爵（Count）、bisschops 主教（Bishop）、koopmans 商人（Merchant）、schip 船（Ship）、anker 锚（Anchor）、munt 铸币（Mint）、bond 联盟（Union）、vrede 和平（Peace）、klok 钟（Bell）、kroon 王冠（Crown）、raad 议会（Council）、gilde 行会（Guild）、schutter 射手（Marksman）。

`world/names/streets.yaml` 的 `meersk_words` 同样从后四类里取。

### 人名

- 格式：名 + 姓（`form: plain`）；大公家族用名加序数（福尔克特三世 Folkert III）。
- 男名例：Pieter 皮特尔、Hendrik 亨德里克、Geert 盖特、Joost 约斯特、Wiebe 维伯、Maarten 马滕、Klaas 克拉斯、Ruben 鲁本、Folkert 福尔克特、Tjark 特亚尔克、Willem 维莱姆、Jurre 尤勒、Bram 布拉姆、Sietse 西特瑟、Dirk 迪尔克、Lambert 兰布特、Onno 奥诺、Evert 埃弗特。
- 女名例：Annelies 阿内利斯、Wiebke 维布克、Marieke 马里克、Femke 芬克、Hilde 希尔德、Geesje 盖斯耶、Liesbet 利斯贝特、Antje 安特耶、Swaantje 斯万特耶、Mechteld 梅赫特尔德、Trientje 特林特耶、Noor 诺尔、Fenna 费纳、Machteld 马赫特尔德、Elske 埃尔斯克、Jantien 扬廷、Roosje 罗斯耶、Greetje 格雷特耶。女名的指小词尾 -tje、-ke、-je 是南方和东部乡村的特色。
- 姓氏五种构成：① **van / van der / ter / ten** + 地名或地形词（约三成，东部低地多）；② 弗里西亚式 **-sma、-stra、-inga、-ema**（东北海岸）；③ 职业和地形 + **-man、-ing**（Vloetman、Sluisman、Wolding）；④ 父名 **-sen**（南方半岛、港口）；⑤ 两个词连写（Molenhorst、Roodenkamp、Meerwold）。大公国的旧贵族用 de + 动物或纹章（de Valck）。
- 姓氏例：van der Koog 范德科格、ter Braak 特尔布拉克、van Stroomen 范斯特罗门、de Valck 德法尔克、van Butenhoek 范布滕胡克、ten Wolde 滕沃尔德、Dieksma 迪克斯马、Hoevinga 胡芬加、Swaanstra 斯万斯特拉、Heidema 海德马、Wolding 沃尔丁、Vloetman 弗卢特曼、Sluisman 斯卢伊斯曼、Molenhorst 莫伦霍尔斯特、Roodenkamp 罗登坎普、Koopmansen 科普曼森、Lichtveld 利赫特费尔德、Elzinga 埃尔津加、Meerwold 梅沃尔德、Brugstra 布鲁格斯特拉。
- 避开真实的常见荷兰姓氏原样（de Jong、Jansen、de Vries、van den Berg、Bakker 等）和真实名人的全名。
- 宗教：天主教家庭（南方）多用圣人名（Maarten、Lambert、Liesbet），归正宗家庭（东部）多用旧约名和弗里西亚名。

### 中文音译

先规范化：sch = s + ch，ch、h 都按「赫」行（哈 赫 希 霍 胡 许）；v 按 f 行，w 按 w 行；oe 按 u，uu、ü 按 y 行，ö、eu 按 e 行，ie 按 i；ei、ai 用「艾」行，ou、au 用「奥」行；长元音、双辅音按单个。取字同哈尔维语的表，另加三行和几条规则：

| | a | e | i | o | u | ü | an | en | in | on | un | 单独 | 词尾 -e |
|:--|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| f、v | 法 | 费 | 菲 | 福 | 富 | 菲 | 凡 | 芬 | 芬 | 丰 | 丰 | 弗 | 弗 |
| w | 瓦 | 韦 | 维 | 沃 | 武 | 维 | 万 | 文 | 温 | 翁 | 文 | 夫 | 韦 |
| z | 扎 | 泽 | 齐 | 佐 | 祖 | 聚 | 赞 | 曾 | 津 | 宗 | 尊 | 兹 | 泽 |
| h、ch | 哈 | 赫 | 希 | 霍 | 胡 | 许 | 汉 | 亨 | 欣 | 洪 | 洪 | 赫 | 赫 |

- **弱元音**：非首音节的 -e（词尾）用辅音的弱读字：讷（n）、勒（l、r）、默（m）、德、特、克、格、瑟、泽、弗、韦、伯、珀；-en 用鼻音行的 e 列（ken 肯、ten 滕、len 伦）；-er、-el 写「辅音单字 + 尔」，在复合词中间省去「尔」（Ooster-mond 奥斯特蒙德、Wester-duun 韦斯特丁、Anker-wiek 安克维克）。非首音节的 te、ke 写「特、克」。
- 长元音后、辅音前的 r 不译（Noord 诺德、Meersk 梅斯克、Valkenoord 法尔肯诺德）；短元音后的 r 写「尔」（Markstede 马尔克斯特德、Hertogs 赫尔托格斯）。
- ng 后接元音时拆开（lange 兰格）。
- **约定俗成的词尾**（只在复合词末尾）：-haven **港**（Butenhaven 布滕港）、-borg **堡**（Steenborg 斯滕堡）、-land **兰**（Stroomland 斯特罗姆兰）、-dam **丹**（Vloetdam 弗卢特丹）、-berg **贝格**（Druvenberg 德鲁芬贝格）。
- 复合词按词素分别音译再连起来；后一个词素以元音开头时与前面连读（Valken-oord 法尔肯诺德、Licht-oog 利赫托格）。
- 姓氏里的小词：van 范、van der 范德、de 德、ter 特尔、ten 滕。人名一律按本表逐字音译，不套用荷兰语的习惯译名（Pieter 写「皮特尔」不写「彼得」），这样同一个原文只有一种写法。
- 自然地物通名意译：Braakmeer（湖）布拉克湖、Harkenrug 哈尔肯岭、Vloet 弗卢特河、Vloetmonde 弗卢特河口湾；城市名整体音译（Braakmeer 城 布拉克梅尔）。
- 例：Oostermond 奥斯特蒙德、Lichtveld 利赫特费尔德、Koopmansborg 科普曼斯堡、Hertogshaven 赫尔托格斯港、Sterrenhoek 斯特伦胡克、Bisschopswold 比斯霍普斯沃尔德。

## 三、两种语言的关系

- 没有亲缘关系。千年相邻留下了成对的借词：kroon / kroon「王冠」、piisp / bisschop「主教」、tor / markt「集市」、käräj / raad「议会」；同一条河两个名字（上游 Vuola、下游 Vloet），同一个湖两个名字（Hopejärv、Sulvermar）。
- 跨界地名各用各的：韦拉马人把奥斯特蒙德叫 Idasuu「东河口」，斯特罗姆兰人把海尔米林叫 Parelborg「珍珠堡」。这些别名只写进名片正文，不写进 `names`。
- 联盟区的地名一律双语（见城市表）；联盟部队、机关的原文名两种语言各一个，排列顺序每年 1 月 1 日对调一次（偶数年哈尔维语在前）。
- 少数语言：北部冻原的驯鹿牧民说哈尔维语的波罗方言（不另设标签）；移民语言不设标签。

## 四、命名档案（`world/names/profiles.yaml`）

| 国家 | 语言比例 | 偏向的标签 | 说明 |
|:--|:--|:--|:--|
| 韦拉马 | 哈尔维 92、梅斯克 5、英语 3 | coast（-nen）、inland（-la） | 东部边境拉亚林有梅斯克语少数 |
| 雷冯 | 哈尔维 90、梅斯克 6、英语 4 | canton（-ste）、tundra（连写姓） | 库尔达西尔德的银行界有梅斯克语和外籍姓 |
| 斯特罗姆兰 | 梅斯克 88、哈尔维 5、英语 4、中文 3 | lowland（van der）、frisian（-sma） | 利赫特费尔德和斯万布鲁格有华裔和外籍工程师 |
| 法尔肯诺德 | 梅斯克 84、哈尔维 4、英语 9、西班牙语 3 | south（-sen、-tje）、noble（de） | 影视和游戏业外籍多 |
| 联盟区 | 哈尔维 48、梅斯克 36、英语 12、其他 4 | — | 按任职者的国籍取名，不按联盟区本身 |

人名库规模目标（与维德拉的瓦尼亚语相当）：每种语言名 900 个以上、姓 1,400 个以上，`freq`、`era`、`region`、`religion`、`class` 按 [names.md](../names.md) 填。
