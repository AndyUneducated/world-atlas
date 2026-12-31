# 荣誉和政党的欠账：已清空（M314 → M317）

`pipeline/atlas/debt.py` 的四类欠账指到这一页：`honour_without_grade`、`honour_without_year`、`honour_without_inscription`（检查 `orders.honour_errors`）和 `seat_for_another_party`（检查 `people.party_errors`）。M317 把它们全部清空，`world/registry/debt.yaml` 里已经没有这四个名单；清空过的类别不能再回来，新内容出同样的错直接报错。

怎样改的（逐条的决定在迁移脚本的数据里：`pipeline/tools/migrations/m317_honours.yaml`，由 `m317_content.py` 套用，再跑 0 处）：

- **334 条分级的勋章没有写等级**：291 条人物按获授那一年的职务和军衔补了 `grade`；40 条是部队，18 枚勋章写了 `ungraded: {…, holders: own_units}`（集体授予本国部队、不分级；本国的人物漏写等级仍然报错）；3 条家庭奖章因名片上没有与章程相符的缘由而删去。
- **2 条没有年份**：补了 `years`。其中第 2 野战医院团的 2032 年是推断（名片上没有年份），用户接受。
- **1 条没有题字**：补了 `inscription`。
- **1 条以别的党的名义任职**：国家记录在这个席位上写明 `party`（`GovernmentSeatWritten`，见 [schema.md](../schema.md)）；检查 `partyorg.seat_party_errors`。

勋章名片上的「等级未载 / Grade not recorded」标题和 i18n 里的两个词已删除：每位持有者要么在一个等级下，要么在勋章自己说明的「不带等级」下，构建和 `npm run test:site` 都查。
