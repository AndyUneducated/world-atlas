# 荣誉和政党的已知欠账（M314 → M317）

这一页是 `world/registry/debt.yaml` 里四类欠账的说明和建议改法（`pipeline/atlas/debt.py` 的 `CLASSES` 指到这里）。获授早于设立的那一类另见 [award-years.md](award-years.md)。
每一类由哪条检查发现、每个案例怎么改写在下面。改好一条，就从 `debt.yaml` 划掉一条并把 `debt-ceiling.yaml` 的数字降到新的条数；不划、不降，构建都不通过。名单只减不增：新内容出同样的错直接报错。
不展示文字的名片和别的名片一样只列编号。

## honour_without_grade：分级的勋章没有写等级（334 条，41 枚勋章）

检查：`pipeline/atlas/orders.py` 的 `honour_errors`。勋章有 `grades`，持有者的记录没有 `grade`，而勋章没有声明「不带等级也是一种持有方式」（`ungraded`），或者声明了但这位持有者不在它的 `holders` 范围里。案例键：`持有者 勋章 第一次获授的年份`。

在这类欠账清空之前，勋章名片把这些持有者单列在「等级未载 / Grade not recorded」下面（`src/components/Order.tsx`，i18n 的 `orderGradeNotRecorded`）；清空之后这个标题和这两个词一起删掉。

两种改法，逐枚勋章定一种：

1. 这枚勋章确实只按等级授予：给每位持有者补 `grade`（按其职务和当时的级别，参照同一枚勋章已有等级的持有者）。
2. 这枚勋章确实有不带等级的持有方式（授给部队的军旗、授给本国人不分级）：在勋章记录上写 `ungraded: {zh, en, holders: own | any}`，说明这种持有叫什么、谁可以。

| 勋章 | 颁授者 | 等级 | 未写等级 | 其中部队 | 建议 |
|:--|:--|:--|--:|--:|:--|
| ord_6p7q7r 十星勋章 | 安博哈拉基督教联邦 | 大绶级、司令级、军官级、骑士级 | 105 | 0 | 写了等级的只有 1 条：多半是名片普遍漏写，按职务逐人补 `grade`（文官多为最低一两级，元首、政府首脑为最高级） |
| ord_pkr7wh 祖国功勋勋章 | 卡斯特里亚共和国 | 一级、二级、三级、四级 | 29 | 0 | 已有 132 条写了等级：参照他们，逐人补 `grade` |
| ord_2zr9rk 一心团结勋章 | 马索沃利民主主义人民共和国 | 特级、一级、二级、三级 | 28 | 0 | 已有 274 条写了等级：参照他们，逐人补 `grade` |
| ord_enscr2 苏丹功绩奖章 | 努西拉苏丹国 | 金质、银质、铜质 | 27 | 0 | 已有 45 条写了等级：参照他们，逐人补 `grade` |
| ord_8bxgcc 共和国功绩勋章 | 贝洛瓦共和国 | 大十字章、司令勋章、军官勋章、骑士勋章 | 26 | 3 | 写了等级的只有 1 条：多半是名片普遍漏写，按职务逐人补 `grade`（文官多为最低一两级，元首、政府首脑为最高级） |
| ord_zx281x 新月与星勋章 | 萨希利亚伊斯兰共和国 | 大绶章、一等、二等、三等 | 10 | 1 | 写了等级的只有 2 条：多半是名片普遍漏写，按职务逐人补 `grade`（文官多为最低一两级，元首、政府首脑为最高级） |
| ord_79h7ln 苏丹军功勋章 | 努西拉苏丹国 | 一级、二级、三级 | 9 | 9 | 全部是部队：多半是授给军旗、不分等级，定下后写 `ungraded`（`holders` 若只限部队，需先给 `ungraded_holders` 加一个值）；否则逐支补等级 |
| ord_bkb5m0 九重葛勋章 | 萨拉卡公国 | 君主、成员 | 9 | 1 | 已有 6 条写了等级：参照他们，逐人补 `grade` |
| ord_hh2qpx 六世家勋章 | 努西拉苏丹国 | 大项链、胸章 | 7 | 1 | 已有 2 条写了等级：参照他们，逐人补 `grade` |
| ord_sj9hze 雷鸣之谷勋章 | 洛哈瓦托王国 | 君主、司令级、军官级、骑士级 | 6 | 6 | 全部是部队：多半是授给军旗、不分等级，定下后写 `ungraded`（`holders` 若只限部队，需先给 `ungraded_holders` 加一个值）；否则逐支补等级 |
| ord_vjjh5p 三谷勋章 | 特里瓦莱共和国 | 大绶章、颈章、胸章 | 6 | 4 | 已有 4 条写了等级：参照他们，逐人补 `grade` |
| ord_xscw4r 复兴勋章 | 卡斯特里亚共和国 | 一级、二级 | 6 | 0 | 已有 13 条写了等级：参照他们，逐人补 `grade` |
| ord_n9m48h 王室功绩勋章 | 洛哈瓦托王国 | 君主、大十字章、大军官级、司令级、军官级、成员级 | 5 | 1 | 已有 36 条写了等级：参照他们，逐人补 `grade` |
| ord_8k7m6a 联邦国防军荣誉十字 | 瓦尼亚联邦共和国 | 金质、银质、铜质 | 5 | 0 | 已有 188 条写了等级：参照他们，逐人补 `grade` |
| ord_tfbq5t 火焰百合勋章 | 梅纳瓦利国家拯救共和国 | 大十字章、司令勋章、军官勋章、骑士勋章 | 5 | 0 | 已有 46 条写了等级：参照他们，逐人补 `grade` |
| ord_9khb3d 总统功绩勋章 | 安博维共和国 | 大绶章、司令勋章、军官勋章、骑士勋章 | 4 | 3 | 已有 27 条写了等级：参照他们，逐人补 `grade` |
| ord_wye7ht 沿海战争战功勋章 | 马索沃利民主主义人民共和国 | 一级、二级、三级 | 4 | 0 | 已有 82 条写了等级：参照他们，逐人补 `grade` |
| ord_knj634 国民团结勋章 | 安博维共和国 | 大十字章、司令勋章、军官勋章、骑士勋章 | 3 | 1 | 已有 46 条写了等级：参照他们，逐人补 `grade` |
| ord_njfexd 香草花勋章 | 安博维共和国 | 大十字章、大绶章、司令勋章、军官勋章、骑士勋章 | 3 | 1 | 已有 11 条写了等级：参照他们，逐人补 `grade` |
| ord_krage9 海湾之星勋章 | 贝洛瓦共和国 | 大十字章、司令勋章、军官勋章、骑士勋章 | 3 | 0 | 已有 8 条写了等级：参照他们，逐人补 `grade` |
| ord_956gxs 家庭奖章 | 安博哈拉基督教联邦 | 金质、银质、铜质 | 3 | 0 | 写了等级的只有 0 条：多半是名片普遍漏写，按职务逐人补 `grade`（文官多为最低一两级，元首、政府首脑为最高级） |
| ord_81qxqr 帝国功勋十字勋章 | 大齐马罗沃帝国 | 一级、二级、三级 | 3 | 0 | 已有 296 条写了等级：参照他们，逐人补 `grade` |
| ord_yajawb 雷米大公勋章 | 萨拉卡公国 | 君主、大十字章、大军官勋章、司令勋章、军官勋章、骑士勋章 | 2 | 2 | 全部是部队：多半是授给军旗、不分等级，定下后写 `ungraded`（`holders` 若只限部队，需先给 `ungraded_holders` 加一个值）；否则逐支补等级 |
| ord_tbhndq 金舵勋章 | 瓦罗纳商业共和国 | 大十字章、指挥官级、军官级、骑士级 | 2 | 2 | 全部是部队：多半是授给军旗、不分等级，定下后写 `ungraded`（`holders` 若只限部队，需先给 `ungraded_holders` 加一个值）；否则逐支补等级 |
| ord_wh22ep 金新月勋章 | 努西拉苏丹国 | 君主、一级、二级、三级 | 2 | 1 | 已有 48 条写了等级：参照他们，逐人补 `grade` |
| ord_a9ykan 绿海龟勋章 | 努西拉苏丹国 | 一级、二级 | 2 | 0 | 已有 1 条写了等级：参照他们，逐人补 `grade` |
| ord_pd0tm4 联合共和国勋章 | 拉诺瓦联合共和国 | 大项链、大十字章、司令级、成员级 | 2 | 0 | 已有 3 条写了等级：参照他们，逐人补 `grade` |
| ord_a1gaas 努西尔勋章 | 努西拉苏丹国 | 创立者与君主、君主、勋友 | 2 | 0 | 已有 5 条写了等级：参照他们，逐人补 `grade` |
| ord_wdbph4 国家拯救勋章 | 梅纳瓦利国家拯救共和国 | 大十字章、大军官勋章、司令勋章、军官勋章、骑士勋章 | 2 | 0 | 已有 136 条写了等级：参照他们，逐人补 `grade` |
| ord_x5jpyg 秩序与纪律勋章 | 梅纳瓦利国家拯救共和国 | 一级、二级、三级 | 2 | 0 | 已有 126 条写了等级：参照他们，逐人补 `grade` |
| ord_f3c7zq 高原十字勋章 | 安博哈拉基督教联邦 | 大十字章、司令十字章、官佐十字章、十字章 | 2 | 0 | 已有 7 条写了等级：参照他们，逐人补 `grade` |
| ord_wst0ae 大公功绩十字 | 法尔肯诺德大公国 | 金质、银质、铜质 | 1 | 1 | 全部是部队：多半是授给军旗、不分等级，定下后写 `ungraded`（`holders` 若只限部队，需先给 `ungraded_holders` 加一个值）；否则逐支补等级 |
| ord_vcw9tw 北方之灯勋章 | 塞韦尔纳共和国 | 大十字章、司令章、军官章、骑士章 | 1 | 1 | 全部是部队：多半是授给军旗、不分等级，定下后写 `ungraded`（`holders` 若只限部队，需先给 `ungraded_holders` 加一个值）；否则逐支补等级 |
| ord_wq23w5 珍珠王冠勋章 | 韦拉马王国 | 君主、大十字、大军官、司令、军官、骑士 | 1 | 1 | 全部是部队：多半是授给军旗、不分等级，定下后写 `ungraded`（`holders` 若只限部队，需先给 `ungraded_holders` 加一个值）；否则逐支补等级 |
| ord_xs7xbb 三环勋章 | 萨马伊自由邦 | 大项链、大十字章、司令级、军官级、骑士级 | 1 | 1 | 全部是部队：多半是授给军旗、不分等级，定下后写 `ungraded`（`holders` 若只限部队，需先给 `ungraded_holders` 加一个值）；否则逐支补等级 |
| ord_s18kx7 王冠勋章 | 米拉卡王国 | 君主、大十字章、司令勋章、官佐勋章、骑士勋章 | 1 | 0 | 已有 26 条写了等级：参照他们，逐人补 `grade` |
| ord_p70j9k 八辐法轮勋章 | 洛哈瓦托王国 | 君主、大十字章、大军官级、司令级 | 1 | 0 | 已有 5 条写了等级：参照他们，逐人补 `grade` |
| ord_0pythd 帝国金鹰勋章 | 大齐马罗沃帝国 | 特级、一级、二级、三级 | 1 | 0 | 已有 60 条写了等级：参照他们，逐人补 `grade` |
| ord_p8bw3r 萨马伊火山勋章 | 萨马伊自由邦 | 大十字章、司令级、军官级、骑士级 | 1 | 0 | 已有 16 条写了等级：参照他们，逐人补 `grade` |
| ord_v243vh 战士荣誉勋章 | 马索沃利民主主义人民共和国 | 一级、二级、三级 | 1 | 0 | 已有 161 条写了等级：参照他们，逐人补 `grade` |
| ord_20f55h 文化功绩勋章 | 萨拉卡公国 | 君主、成员 | 1 | 0 | 已有 3 条写了等级：参照他们，逐人补 `grade` |

各枚勋章的案例（持有者编号，括号里是第一次获授的年份）：

- **ord_6p7q7r 十星勋章**：per_0e20mz（2047）、per_0ev475（2047）、per_0fbp0y（2036）、per_0kh0rd（2046）、per_104tfs（2040）、per_1a6pam（2045）、per_25rpyz（2040）、per_2bmgmn（2046）、per_2ppemx（2044）、per_2rt7ws（2047）、per_4bjqea（2049）、per_4ess1b（2030）、per_54v87w（2045）、per_5fa91j（2035）、per_5m3hh0（2042）、per_6thr6t（2034）、per_6v6e5s（2040）、per_7e5egq（2041）、per_8056z7（2044）、per_8xxjt1（2045）、per_8xysmn（2040）、per_96zs8f（2036）、per_9dya0w（2045）、per_a04xkj（2043）、per_a5ej0n（2033）、per_aj9s9h（2046）、per_bb0kqn（2048）、per_bgsd7e（2033）、per_bhsykt（2040）、per_bn671r（2042）、per_c760s8（2045）、per_cbn2vt（2034）、per_cerh4x（2048）、per_ct168c（2049）、per_cy4y7r（2047）、per_ds2hm6（2042）、per_dwkgjk（2038）、per_e8jkgh（2047）、per_e989z4（2041）、per_eakc0v（2046）、per_eecezp（2040）、per_fab97q（2043）、per_fkx4p9（2039）、per_gc6wbn（2045）、per_gfww5q（2044）、per_gmbq5s（2044）、per_gs1whk（2044）、per_gww9wp（2036）、per_hq7fa3（2042）、per_hqm09y（2039）、per_j3bfj8（2038）、per_jj12rf（2043）、per_jn6w6a（2046）、per_jq7vvz（2040）、per_jr8g1s（2046）、per_kefxx0（2046）、per_kj6dsq（2046）、per_kqgtz1（2034）、per_kr9efp（2047）、per_ktwqjz（2037）、per_me87gh（2038）、per_mjjk67（2047）、per_mp4pj9（2044）、per_ms5k5b（2047）、per_n854sz（2045）、per_ng111p（2046）、per_nybr2f（2039）、per_q9hxf2（2037）、per_qgq594（2038）、per_qkf56e（2044）、per_qwd61k（2046）、per_r6h5m1（2043）、per_r73jha（2044）、per_rpd5g3（2049）、per_s5rjzc（2036）、per_sff84a（2042）、per_srjra7（2042）、per_stwpak（2046）、per_svd5ee（2044）、per_syaqfr（2047）、per_t567n9（2042）、per_tcd74v（2047）、per_tdyyec（2043）、per_ttqyhk（2032）、per_ty0pj2（2047）、per_v3gpps（2034）、per_v6wzfy（2026）、per_vdxp50（2043）、per_vy8zsc（2045）、per_wd1vht（2048）、per_wm6fxm（2046）、per_wq0dkq（2043）、per_wrncv6（2042）、per_wt8ne8（2046）、per_wzknwk（2046）、per_x725xg（2046）、per_x9y529（2047）、per_xbwjmv（2037）、per_xhymq6（2041）、per_yap5g8（2038）、per_ykrt2t（2046）、per_yqk76e（2045）、per_zkr4kt（2041）、per_zt1rs8（2048）、per_zvb5r9（2046）
- **ord_pkr7wh 祖国功勋勋章**：per_02fzsm（2044）、per_0x6wbn（2047）、per_2a8bgh（2043）、per_57xqzg（2048）、per_6kek15（2042）、per_6vej0m（2042）、per_75tdwj（2044）、per_7rmygp（2048）、per_7xs6sb（2045）、per_acjf9s（2036）、per_bvcph2（2043）、per_dae7yx（2041）、per_embn11（2046）、per_hkvs0z（2046）、per_hwhxyk（2046）、per_hztd97（2049）、per_j3rja5（2039）、per_mjp089（2040）、per_nfzzqc（2045）、per_nkvqdd（2047）、per_qqyd5k（2045）、per_rawemk（2034）、per_rsbr6h（2046）、per_sp8118（2044）、per_sq2x2d（2041）、per_t5zdna（2045）、per_wbfabe（2043）、per_wrvaaq（2044）、per_yj3wck（2040）
- **ord_2zr9rk 一心团结勋章**：per_04bz39（2020）、per_05zjhx（2039）、per_1c56x4（2032）、per_5c0p1z（2029）、per_6sshk2（2020）、per_75rqgy（2032）、per_9wpws7（2031）、per_cq923k（2045）、per_dmsngf（2029）、per_e8g7cb（2022）、per_fa3qzp（2025）、per_fntb6q（2020）、per_fy5fwx（2033）、per_h24x8f（2023）、per_h4m775（2043）、per_harf1y（2020）、per_hxmg9a（2020）、per_n1qfvj（2042）、per_pmj82t（2037）、per_qgscnn（2041）、per_qxfxcb（2020）、per_rx8gne（2020）、per_t11wdb（2037）、per_tmvxf1（2033）、per_tznstx（2035）、per_v4s5nq（2023）、per_wfk30q（2030）、per_ybsq48（2034）
- **ord_enscr2 苏丹功绩奖章**：per_1am191（2034）、per_40502t（2034）、per_4t2efd（2033）、per_6cbtn0（2039）、per_7j8k1v（2045）、per_819gd8（2032）、per_867eng（2028）、per_95gfht（2040）、per_b1473x（2030）、per_dkc0zm（2027）、per_fpvanx（2023）、per_h8j0w9（2040）、per_hvqahr（2034）、per_k4e7af（2038）、per_mtydbt（2029）、per_n1822z（2029）、per_pk4k8n（2032）、per_q9hxf2（2028）、per_qfjz8a（2042）、per_qrzbcx（2028）、per_qx8rhz（2030）、per_rrqyja（2036）、per_vgxhsd（2036）、per_vnren5（2035）、per_wv8k48（2025）、per_z5rzyz（2023）、per_zgheck（2032）
- **ord_8bxgcc 共和国功绩勋章**：mil_bv5bz9（2040）、mil_kvg3k9（2041）、mil_xsjd0c（2041）、per_2de3n2（2038）、per_2n8wy6（2042）、per_3vcjf4（2043）、per_4x46zf（2040）、per_5qtrk6（2040）、per_7491nj（2039）、per_7j0yk4（2040）、per_8teave（2040）、per_8vnva5（2039）、per_dwbz0b（2041）、per_ekffvw（2040）、per_gfbm3f（2040）、per_gtdjq0（2041）、per_h94eed（2041）、per_htdfwq（2039）、per_j68h3p（2041）、per_k57b4k（2039）、per_qy80mc（2037）、per_rv9gdp（2039）、per_svey6y（2040）、per_w66dcy（2040）、per_xb1vmf（2040）、per_zf8gat（2038）
- **ord_zx281x 新月与星勋章**：mil_zs7qdt（2042）、per_48rqhy（2032）、per_4kwkr7（2038）、per_76y96n（2046）、per_b7p7af（2032）、per_bdj0ee（2040）、per_d0h6t0（2042）、per_n2hy6e（2040）、per_tj03t9（2043）、per_ydvyeh（2035）
- **ord_79h7ln 苏丹军功勋章**：mil_1v1q4n（2032）、mil_4jxy39（2032）、mil_c27ya0（2039）、mil_k8jzx2（2044）、mil_kgf37d（2032）、mil_ne5pt2（2032）、mil_v8579v（2035）、mil_yp5gx4（2032）、mil_zktbtz（2035）
- **ord_bkb5m0 九重葛勋章**：mil_3ja95s（2033）、per_1fs989（2027）、per_3vtm6n（2038）、per_9105kd（2033）、per_gq577g（2038）、per_n03c4f（2032）、per_nrmef5（2039）、per_r3y2kp（2043）、per_xjbcmz（2036）
- **ord_hh2qpx 六世家勋章**：mil_v8579v（2042）、per_5dj2z1（2017）、per_5nnn14（2042）、per_867eng（2037）、per_dt0g1m（2040）、per_nspd6w（2042）、per_z5rzyz（2038）
- **ord_sj9hze 雷鸣之谷勋章**：mil_139e91（2031）、mil_jctyk1（2031）、mil_jh0en1（2031）、mil_kn8tf3（2044）、mil_zt2e7k（2044）、mil_zza67k（2044）
- **ord_vjjh5p 三谷勋章**：mil_4ha53p（2021）、mil_56g3en（2020）、mil_9vyh9a（2020）、mil_exkq1y（2020）、per_p83vn3（2038）、per_yahte8（2021）
- **ord_xscw4r 复兴勋章**：per_6sa56f（2044）、per_acjf9s（2048）、per_gmnr9r（2040）、per_j3rja5（2044）、per_mjp089（2045）、per_rawemk（2038）
- **ord_n9m48h 王室功绩勋章**：mil_vrx7fp（2037）、per_8y8sk2（2040）、per_nq9qpe（2042）、per_w62f9c（2039）、per_wg9sg7（2047）
- **ord_8k7m6a 联邦国防军荣誉十字**：per_0g7sd6（2041）、per_12dr5g（2033）、per_hgcdyt（2037）、per_hrajh3（2033）、per_wahpdb（2030）
- **ord_tfbq5t 火焰百合勋章**：per_58t6yp（2045）、per_88tpe9（2033）、per_e17pnf（2042）、per_q26yz4（2040）、per_xcptt8（2038）
- **ord_9khb3d 总统功绩勋章**：mil_238e30（2047）、mil_cdt7fw（2046）、mil_e28hve（2044）、per_vgrk1n（2044）
- **ord_wye7ht 沿海战争战功勋章**：per_5ajbkv（2043）、per_66k70q（2043）、per_nx7dq1（2043）、per_qxfxcb（2043）
- **ord_knj634 国民团结勋章**：mil_2t6mv7（2038）、per_3w4zv5（2037）、per_nq6sq7（2046）
- **ord_njfexd 香草花勋章**：mil_pg5wqd（2041）、per_3w4zv5（2045）、per_vgrk1n（2048）
- **ord_krage9 海湾之星勋章**：per_1jgtem（2039）、per_gg5rgr（2038）、per_ysj232（2040）
- **ord_956gxs 家庭奖章**：per_5xsgzs（2046）、per_6n861k（2034）、per_kh9mf6（2045）
- **ord_81qxqr 帝国功勋十字勋章**：per_gv0yy4（2042）、per_k8gzdq（2026）、per_t1pchg（2045）
- **ord_yajawb 雷米大公勋章**：mil_3ja95s（2017）、mil_wzr8f5（2040）
- **ord_tbhndq 金舵勋章**：mil_6n28q6（2027）、mil_cyda5e（2018）
- **ord_wh22ep 金新月勋章**：mil_v8579v（2033）、per_p5yzdb（2042）
- **ord_a9ykan 绿海龟勋章**：per_136vgx（2046）、per_95gfht（2046）
- **ord_pd0tm4 联合共和国勋章**：per_15wd52（2032）、per_tg3rms（2027）
- **ord_a1gaas 努西尔勋章**：per_5dj2z1（2044）、per_bs8p63（2039）
- **ord_wdbph4 国家拯救勋章**：per_d9z780（2046）、per_gecp6d（2046）
- **ord_x5jpyg 秩序与纪律勋章**：per_e4p9jy（2046）、per_v0fbmb（2045）
- **ord_f3c7zq 高原十字勋章**：per_kqgtz1（2045）、per_n1e5qa（2040）
- **ord_wst0ae 大公功绩十字**：mil_9qr4pr（1921）
- **ord_vcw9tw 北方之灯勋章**：mil_f60gmh（2030）
- **ord_wq23w5 珍珠王冠勋章**：mil_jvh4ep（1912）
- **ord_xs7xbb 三环勋章**：mil_vp9wdk（2022）
- **ord_s18kx7 王冠勋章**：per_48rqhy（2036）
- **ord_p70j9k 八辐法轮勋章**：per_8y8sk2（2045）
- **ord_0pythd 帝国金鹰勋章**：per_a1qqcc（2046）
- **ord_p8bw3r 萨马伊火山勋章**：per_h8jttj（2034）
- **ord_v243vh 战士荣誉勋章**：per_qxfxcb（2019）
- **ord_20f55h 文化功绩勋章**：per_xm0txm（2043）

## honour_without_year：荣誉没有年份（2 条）

检查：`honour_errors`。记录没有 `years`（等级是饰条的没有 `grade_years`）。案例键：`持有者 勋章`。M314 复审时，年份写在说明里的 25 条已经迁进 `years` 并划掉；剩下的两条名片上哪里都没有年份，不能替作者编。

- `mil_6sxjav ord_0zw65c`（和平使命奖章，设立于 2022）：查这位持有者的履历，把获授的年份写进 `years`；查不到依据的，删掉这一条荣誉。
- `per_53xmgr ord_335wxc`（安巴罗之围参战纪念章，设立于 2021）：查这位持有者的履历，把获授的年份写进 `years`；查不到依据的，删掉这一条荣誉。

## honour_without_inscription：有题字的勋章没有写题字（1 条）

检查：`honour_errors`。勋章写了 `inscribed: true`（御赐匾额，每一件有自己的题字），记录没有 `inscription`。案例键：`持有者 勋章 年份`。

- `per_9689qq ord_6hqhad 2036`：给这块匾额拟四字题字（中英文），写进 `inscription`；题字要与此人的职务和受赐的缘由相称，不与已有的匾额重复。

## seat_for_another_party：属于甲党而以乙党名义任职（1 条）

检查：`pipeline/atlas/people.py` 的 `party_errors`。别的名片以某党的名义安排此人任职（部长、市长的 `party`），而此人的 `member_of` 里是另一个党。案例键：`人物 那个党`。

- `per_zxqd29 pty_dhrj5b`：本人是另一个党的主席，国家名片把他的副职记在这个党名下，本人的政党一栏说的是「议长一职由两党共同支持当选」。两处必有一处错：若这个席位是按联合协议分给他本人所在的党，把国家名片上这个席位的 `party` 改成他的党；若席位确实算在这个党的名额里，在两张名片的文字里写明，并由用户定这种情形是否允许（允许的话需要给席位加一个「提名方」字段，与持有者的党分开）。
