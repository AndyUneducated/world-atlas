# 图片的配方：两类欠账

> **M322（2027-01-01）`picture_stale` 清空。** 23 条里 1 条（`per_aagxt0`）是生年被误改成 1898：改回 1922 后画像不再过期；其余 22 张全部重画，逐张看过。`picture_before_recipes` 相应减到 6,735（另含因提衔和改职级重画的 5 张）。下文是清空以前的记录。

M316 起每张画出来的图（肖像、勋章图、冲突和奇观油画、企业标志）都有一条配方，写明它是照什么画的：`world/registry/pictures/*.yaml`，
规则见 [engineering.md](../engineering.md)「图片的配方」。检查在 `pipeline/atlas/pictures.py`（`errors`、`before_recipes`）。

## picture_stale：图画好以后名片改了（23 条，M322 清空）

这一类只装配方开列以前就过期的图，名单逐条和上一次提交比，不能划掉一条再补进另一条（M324 复审）。以后改名片带来的过期（改军衔、改长相）不进名单：在同一次提交之前重画或看图接受，否则 `--lint` 不过。M324 提衔带来的两百多张就是这样处理的。

开列配方时查了每张图最后一次提交那天的源文件，和今天的比：画图所依据的内容后来改过的有 25 张，都是肖像；勋章、油画、标志一张也没有。M317 把其中一人的出生年份改回了画像那天的值（`per_ekpxt5`，1902 年），他的肖像不再过期，剩 24 张；M320 第 2 批把瓦尼亚前总理的生年定为 1919 年并重画了他的肖像（`per_1z4se9`），剩 23 张；这些要重画或看图后接受，和 M318–M322 改写履历时的重画一起做，所以期限是 M322。
案例键是 `编号 改了的几项`，例如 `per_6wk3av rank`。`python pipeline/tools/pictures.py stale` 随时列出（只列编号和项目名，不列内容）。

| 改了什么 | 条数 | 建议 |
|:--|--:|:--|
| `look`（长相描述；其中一条连同军衔） | 10 | 重画：名片写的头发、胡须、眼镜或肤色和画上的可能不同 |
| `age`（年龄，出生或去世年份改过） | 5 | 先看图：差几岁的接受，差一代人的重画 |
| `rank`（只有军衔） | 6 | 先看图：画上的军衔标志本来就分辨不出是哪一级的接受，明显不是军官的重画 |
| `dress`、`headwear`、`rank`（服装；其中一条连同西装颜色 `suit`） | 2 | 重画：换了身份，衣服不对 |

处理一条：

```sh
.venv/bin/python pipeline/tools/portraits.py make per_xxxxxx                        # 在画图的那台 Mac 上重画，配方随之重写
.venv/bin/python pipeline/tools/pictures.py accept per_xxxxxx --because "军衔标志看不出级别"   # 或者看过图，仍然对
```

然后从 `debt.yaml` 的 `picture_stale` 划掉这一条，把 `debt-ceiling.yaml` 的数字减一；不划、不减，构建都不通过。
同一张图后来又改了别的项目，案例键就变了，会按新的问题报错，不会被旧的一条盖住。

有两种过期查不出来，不在这 25 条里：人的职务和部队的制服来自构建结果，旧提交没有留下，比较时用的是今天的；
`portraits.py` 自己的规则（什么人穿什么、什么时候不说国家的长相）改过几次，早期的图可能是按旧规则画的。

## picture_before_recipes：比配方早的图（6,941 条，只计数）

M316 以前画的图没有记下用了什么模型、什么提示词，配方写 `made: before-recipes`，不写工具、模型、种子和提示词（仓库里没有依据的不写），
`fields` 是开列那天名片上的内容（上面 25 张是提交那天的），从此名片一改就能查出。

这一类不在 `debt.yaml` 里逐条列：配方文件自己就写明了是哪些，再抄一份就是同一个事实写两遍。总数钉在 `debt-ceiling.yaml`，只许减少，
并且按案例本身和上一次提交比（哪一张是「配方之前」），不许多出上一次提交没有的一张：
重画一张，配方变成 `made: recipe`，数字减一；新图一定带配方，不会加进来。
252 个企业标志原来也在这一类；M316 复审时用 `logos.py make` 重画，504 个文件逐字节不变，所以它们现在是真配方（工具、fontTools 版本、各项输入的摘要），这一类从 7,193 减到 6,941。这一类没有期限，也不建议为了清空它而重画：图没有错，只是来历没有记下。

## 附：可能出自旧画法规则的肖像（223 张，M316 历史扫描）

这些肖像入库时的源数据，用当时的画图脚本和用今天的代码拼出的提示词不同：画法规则（`portraits.py`）在它们画好以后改过。它们没有计入 `picture_stale`（名片本身没有变），是否重画由用户定；用母版 PNG 里的元数据（提示词、种子）可以逐张确认。扫描不含未入库名单上的人。

per_0b673z, per_0fbp0y, per_0g7sd6, per_0gjx4y, per_0yt2xk, per_0z1ewj, per_11at3t, per_12dr5g, per_144zj9, per_15m1wf
per_1jgtem, per_1mf8yz, per_1sv9fz, per_2aw2br, per_2jytk0, per_2knxf7, per_2wwap9, per_30e9th, per_31gdgk, per_33r90y
per_3gk7ct, per_3wzbwq, per_3ymjfz, per_40502t, per_46bzkc, per_49vege, per_4becd0, per_4kmg3x, per_4vwqbr, per_4x8m41
per_4z8rwj, per_53qf57, per_53xmgr, per_54mg7w, per_55eawq, per_5ajbkv, per_5ayet2, per_5gq94j, per_5qjxb0, per_5txanf
per_5v4m1f, per_66cm9v, per_66k70q, per_677q97, per_686srk, per_6mt3e2, per_6qqgb6, per_6sshk2, per_6wk3av, per_79j8bt
per_7b30n9, per_7h0rc3, per_7knex5, per_7sxkwh, per_7ww78h, per_7zfsh7, per_83v1pt, per_8gseaj, per_8k5c2t, per_8t26j5
per_8tw22v, per_8xjnvw, per_8z4ham, per_9828gx, per_9bj373, per_9fjhay, per_9r0sys, per_a15wj1, per_a1qqcc, per_a66f4d
per_arqqpq, per_asesjq, per_at8b80, per_ax3cn3, per_ayrxf4, per_b140c4, per_b1473x, per_b3ghyg, per_b5hqrn, per_b7p7af
per_bfrnqg, per_bh4a11, per_bs627q, per_bvv8dj, per_bvvrdy, per_c4nnzr, per_c6nnxj, per_cc6dds, per_chw2h0, per_cpk177
per_czvrac, per_d10g65, per_d23x60, per_d432f6, per_d9z780, per_dmsngf, per_dt0g1m, per_e174ar, per_e17pnf, per_e9ka0g
per_eax9aq, per_ek7y39, per_epfx93, per_eqd88n, per_ernpq5, per_etz9v4, per_f82td8, per_ff3aqy, per_fn0yf8, per_g4tyck
per_g6ceej, per_gecp6d, per_ghckk6, per_grghjm, per_gww9wp, per_h9tv20, per_hc7rfr, per_hgcdyt, per_hkfrht, per_hxb651
per_hxtyry, per_j11s5f, per_j4tkv3, per_jdg12c, per_jfw428, per_jkgzd7, per_jxzwm6, per_k21h8f, per_k8kyzp, per_k9efyc
per_kbmtnv, per_kqgtz1, per_kx7113, per_ky6s73, per_kzssae, per_m4qw3a, per_m9d5dv, per_mfxprd, per_mgc5gs, per_mmb7n5
per_mxe7j6, per_n02jrq, per_n1e5qa, per_n1pc66, per_n7pzj1, per_n9fnb3, per_naxmks, per_nmqazf, per_nvf672, per_nx7dq1
per_p2ckbp, per_pagqx2, per_pay9jf, per_pfkjag, per_pgsde1, per_pwyd4e, per_qrzbcx, per_qt1v57, per_qw9wvf, per_qxfxcb
per_r2ydmm, per_rab4h7, per_rh8t0a, per_rm7bwy, per_rx8gne, per_s50sd5, per_s5rjzc, per_sa4xtt, per_sf8xqh, per_sre8q9
per_ssezga, per_svkcdx, per_svxre1, per_swqgfm, per_sy7n4x, per_t5f2ra, per_t5zdna, per_tdwqvx, per_tj03t9, per_tjdea2
per_trdkyf, per_tzp42v, per_v0fbmb, per_v65ehx, per_v6wzfy, per_v77yj5, per_va49kh, per_vh0nyf, per_vnren5, per_vp7fge
per_vvpbbv, per_w28kqr, per_w3a5sa, per_w615tb, per_wa2j8p, per_wtncmr, per_wxje6j, per_wytaeb, per_wzknwk, per_x0ncra
per_x8t0c4, per_x8w6ta, per_xc3kyg, per_xs8v3e, per_xvnhkw, per_xw3dr5, per_xzebs5, per_y28fz1, per_y84njg, per_y8sxnd
per_ya2jjx, per_yap5g8, per_ykbptq, per_ymprg0, per_yr4dzh, per_ysj232, per_ysvyt3, per_yvvejf, per_z0esep, per_z0x8x8
per_z8ywg4, per_zpe39v, per_ztakgm
