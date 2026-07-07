# ODQ2026 第一轮 EDA 摘要

## 1. 数据资产概览

| 数据集 | 记录粒度 | 行数 | 起始日期 | 结束日期 |
| --- | --- | ---: | --- | --- |
| H2O_FoodMS | 会員マスタ | 193,154 | - | - |
| H2O_POS | 商品明細行 | 47,175,629 | 2025-04-01 | 2026-03-31 |
| NANKAI_IC | OD行程 | 185,069,552 | 2025-04-01 | 2026-03-31 |
| NANKAI_QR | tapイベント | 3,020,486 | 2025-04-01 | 2026-03-31 |
| NANKAI_VISA | OD行程 | 2,460,413 | 2025-04-01 | 2026-03-31 |

## 2. 口径提醒

- `H2O_POS` 一行是商品明细，不是订单，也不是来店。
- `NANKAI_QR` 一行是单次 tap 事件，不是 OD，因此只能和 IC/Visa 在“事件量”层面比较，不能直接比较 OD 对。
- `IC_磁気` / `Visaタッチ` 出现 `降車時刻 < 乗車時刻` 时已按跨日行程保留。

## 3. 第一轮观察

- `H2O_POS` 共 47,175,629 行，其中食品会员 ID 缺失 1,253,144 行，约 2.7%。
- H2O 销售额最高的门店是 `Ｉ天下茶屋`，销售额最高的 `depart` 是 `加工食品`。
- `NANKAI_IC` 是绝对主量级，全年 185,069,552 行；`Visaタッチ` 为 2,460,413 行；`QR` 为 3,020,486 个 tap 事件。
- NANKAI 总事件量最高的站点是 `難波`，总量最高的 OD 是 `難波 → 関西空港`。
- 从周内/周末对比看，工作日平均 H2O 日销售额约 37817958，周末约 41877003；工作日平均 IC 行程约 548362，周末约 403338。
- NANKAI 三种渠道的全年原始记录量对比为：IC_磁気=185,069,552 / QR=3,020,486 / Visaタッチ=2,460,413。

## 4. 下一步深挖方向

- 先做“工作日/周末 × 时段 × 门店/站点”的联动观察，找消费与出行是否存在同步峰谷。
- 优先围绕高流量站点及其周边商圈切题，再补 POI、人口、旅游、机场等 open data。
- 若要构造更接近“购物行为”的指标，需要额外设计 POS 聚合规则，不能直接把商品行当订单。

## 5. 图表清单

- `eda/output/figures/h2o_daily_metrics.png`
- `eda/output/figures/h2o_hourly_item_rows.png`
- `eda/output/figures/h2o_top_stores.png`
- `eda/output/figures/h2o_top_departs.png`
- `eda/output/figures/h2o_member_age_gender.png`
- `eda/output/figures/nankai_monthly_channels.png`
- `eda/output/figures/nankai_hourly_board_events.png`
- `eda/output/figures/nankai_top_stations.png`
- `eda/output/figures/nankai_top_od_pairs.png`
- `eda/output/figures/cross_source_monthly_index.png`
