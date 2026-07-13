# ODQ2026 第一轮 EDA 摘要

## 1. 数据资产概览

| 数据集 | 记录粒度 | 行数 | 起始日期 | 结束日期 |
| --- | --- | ---: | --- | --- |
| H2O_FoodMS | 会員マスタ | 193,154 | - | - |
| H2O_HyakkatenMS | 百貨店会員マスタ | 17,600 | - | - |
| H2O_HyakkatenTR | 百貨店購買明細行 | 2,221,335 | 2025-04-01 | 2026-03-31 |
| H2O_POS | 商品明細行 | 47,175,629 | 2025-04-01 | 2026-03-31 |
| NANKAI_IC | OD行程 | 192,402,468 | 2025-04-01 | 2026-03-31 |
| NANKAI_QR | tapイベント | 3,020,486 | 2025-04-01 | 2026-03-31 |
| NANKAI_VISA | OD行程 | 2,460,413 | 2025-04-01 | 2026-03-31 |

## 2. 口径提醒

- `H2O_POS` 一行是食品超市商品明细，不是订单，也不是来店。
- `H2O_HyakkatenTR` 一行是百货店购入明细；`计上额` 与食品超市的税前购买金额不是同一金额口径，不宜直接合计。
- `NANKAI_QR` 一行是单次 tap 事件，不是 OD，因此只能和 IC/Visa 在“事件量”层面比较，不能直接比较 OD 对。
- `IC_磁気` / `Visaタッチ` 出现 `降車時刻 < 乗車時刻` 时已按跨日行程保留。
- 当前结果已纳入更新后的 `202507_od_data.csv`；所有 NANKAI 指标均以本轮 DuckDB 实际解析结果为准。

## 3. 第一轮观察

- `H2O_POS` 共 47,175,629 行，其中食品会员 ID 缺失 1,253,144 行，约 2.7%。
- 食品超市销售额最高的门店是 `Ｉ天下茶屋`，销售额最高的 `depart` 是 `加工食品`。
- 百货店交易共 2,221,335 行，计上额最高门店是 `阪急うめだ本店`，最高大分类是 `ラグジュアリー`。
- `NANKAI_IC` 是绝对主量级，全年 192,402,468 行；`Visaタッチ` 为 2,460,413 行；`QR` 为 3,020,486 个 tap 事件。
- NANKAI 总事件量最高的站点是 `難波`，总量最高的 OD 是 `難波 → 関西空港`。
- 从周内/周末对比看，工作日平均 H2O 日销售额约 37817958，周末约 41877003；工作日平均 IC 行程约 570928，周末约 417214。
- 百货店工作日平均日计上额约 22046764，周末约 34626684。
- 食品交易活跃会员约 173,039，百货交易活跃会员约 13,767；但两张交易表的跨业态关联 ID 均为 0，当前不能进行个人级双业态会员追踪。
- 百货店日计上额与 NANKAI 日客流的全期相关系数为：IC=-0.516、Visa=0.380、QR=0.400；这是同期共变，不代表客流直接带来销售。
- NANKAI 三种渠道的全年原始记录量对比为：IC_磁気=192,402,468 / QR=3,020,486 / Visaタッチ=2,460,413。

## 4. 建议的下一步深挖方向

- 先做“工作日/周末 × 时段 × 门店/站点”的联动观察，找消费与出行是否存在同步峰谷。
- 优先围绕高流量站点及其周边商圈切题，再补 POI、人口、旅游、机场等 open data。
- 若要构造更接近“购物行为”的指标，需要额外设计 POS 聚合规则，不能直接把商品行当订单。
- 由于跨业态关联 ID 实际为空，食品超市与百货店应先做年龄、性别、居住地和品类结构的群体级比较，不能声称识别到同一会员的跨业态转化。
- 将百货店日度计上额与 NANKAI 客流分别做工作日/周末、月份和重点站点联动，避免把两种 H2O 金额口径直接相加。

## 5. 图表清单

- `eda/output/figures/cross_source_monthly_index.png`
- `eda/output/figures/h2o_daily_metrics.png`
- `eda/output/figures/h2o_hourly_item_rows.png`
- `eda/output/figures/h2o_hyakkaten_daily_metrics.png`
- `eda/output/figures/h2o_hyakkaten_top_categories.png`
- `eda/output/figures/h2o_member_age_gender.png`
- `eda/output/figures/h2o_top_departs.png`
- `eda/output/figures/h2o_top_stores.png`
- `eda/output/figures/nankai_hourly_board_events.png`
- `eda/output/figures/nankai_monthly_channels.png`
- `eda/output/figures/nankai_top_od_pairs.png`
- `eda/output/figures/nankai_top_stations.png`
