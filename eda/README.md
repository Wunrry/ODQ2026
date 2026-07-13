# ODQ2026 第一轮 EDA 管道

这套 EDA 管道面向 `H2O` 与 `NANKAI` 官方数据的第一轮摸底，目标不是直接做建模，而是先建立团队对数据的共同认知：

- 每张表的记录粒度是什么
- 哪些字段能直接比较，哪些不能
- 时间、空间、人群、渠道层面的基础分布如何
- 哪些观察值得进入后续的 insight / 选题讨论

## 为什么这样设计

- 原始数据体量大：`H2O` 食品 POS 明细约 4717 万行、百货店明细约 222 万行，`NANKAI` IC/磁気 OD 为亿级数据。
- 第一轮工作更适合走“全量扫描 + 聚合输出”，而不是把大 CSV 整体读进 `pandas`。
- 因此默认技术路线选 `DuckDB + Python`：
  - `DuckDB` 负责直接扫描 CSV 并做聚合；
  - `Python` 负责整理字段字典、写摘要、出图。

## 关键口径

- `H2O` POS 一行是**商品明细行**，不是一次购物单，也不是一次来店。
- `H2O/FoodMS.csv` 是**会员主数据**。
- `H2O/大阪公立大学データコンペ_百貨店_匿名後.csv` 是**百货店购买明细**，一行同样不是订单。
- `H2O/HyakkatenMS.csv` 是**百货店会员主数据**。
- `NANKAI` 的 `IC_磁気` 与 `タッチ決済` 一行是**一次 OD 行程**。
- `NANKAI/QR` 一行是**单次乘车或降车 tap 事件**，不能直接当作 OD。
- `IC_磁気` 与 `タッチ決済` 如果出现 `降車時刻 < 乗車時刻`，按**跨日行程**处理，不直接删掉。

## 输出内容

运行后会在 `eda/output` 下生成：

- `summary.md`：第一轮 EDA 摘要，可直接拿去组会
- `tables/*.csv`：聚合结果表
- `tables/dictionaries/*.csv`：从官方定义书抽出的字段字典
- `figures/*.png`：10 张核心图
- `odq2026_eda.duckdb`：聚合缓存数据库
- `run_manifest.json`：运行时间、线程数、输出文件清单

## 运行方式

在仓库根目录执行：

```bash
uv run \
  --with duckdb \
  --with openpyxl \
  --with matplotlib \
  --with japanize-matplotlib \
  python -m eda.run_eda
```

如果只想更新表和摘要，不生成图片：

```bash
uv run \
  --with duckdb \
  --with openpyxl \
  python -m eda.run_eda --skip-figures
```

如果已经执行过 `uv sync`，也可以直接使用脚本入口：

```bash
uv run odq2026-eda --skip-figures
```
## 性能排障文档
`eda/PERFORMANCE_NOTES.md`

## 主要输出表

- `dataset_inventory.csv`
- `quality_flags.csv`
- `h2o_daily_metrics.csv`
- `h2o_daily_store_metrics.csv`
- `h2o_hourly_metrics.csv`
- `h2o_category_metrics.csv`
- `h2o_member_profile.csv`
- `h2o_hyakkaten_daily_metrics.csv`
- `h2o_hyakkaten_store_metrics.csv`
- `h2o_hyakkaten_category_metrics.csv`
- `h2o_hyakkaten_member_profile.csv`
- `h2o_cross_business_member_metrics.csv`
- `h2o_hyakkaten_nankai_alignment_metrics.csv`
- `nankai_monthly_channel_metrics.csv`
- `nankai_daily_channel_metrics.csv`
- `nankai_hourly_channel_metrics.csv`
- `nankai_station_channel_metrics.csv`
- `nankai_daily_station_channel_metrics.csv`
- `nankai_od_channel_metrics.csv`
- `nankai_daily_od_top_metrics.csv`
- `cross_source_calendar_view.csv`

## 设计原则

- **保留 raw 语义**：不改原始文件，不强行先做英文翻译。
- **统一解析口径**：先把日期、时间、跨日、空值规则统一。
- **先产出稳定聚合层**：第一轮先建立可复用的“日 / 时段 / 门店 / 站点 / 渠道”分析底表。
- **先支持 insight，再支持建模**：输出优先服务于选题、讲故事、找开放数据切口。
