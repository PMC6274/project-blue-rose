# Project Blue Rose · 蓝玫瑰计划

[下载首版数据集](https://github.com/PMC6274/project-blue-rose/releases/tag/v0.1.0) · [字段说明](DATASET.md) · [英文文档](README.md)

首版整理了美国国家档案馆 [UAP 电子档案](https://www.archives.gov/research/catalog/catalog-bulk-downloads/uap-bulk-download)中的 9 个系列，包含 718 条档案记录和 721 条文件索引。档案数量不能直接代表独立目击事件数量。

建议先用电子表格打开 records.csv。按 naid 可以关联 objects.csv 中的文件。也可以用 SQLite 打开 blue-rose.sqlite，运行 [分析示例](analysis.sql)。

FAA 的 575 条记录中，16 条标题日期与档案描述中的报告日期不同。两个日期均保留，date_check 为 conflict。另有 22 条未提取到报告区域。其他机构的日期没有推断填充。

## 本地复现

使用 Python 3.11 或更新版本，在项目虚拟环境中运行以下命令。

```bash
python -m pip install -e .
bluerose sync
bluerose download --agency FAA --agency FBI --bundle
bluerose build --audit-bundles
```

原始文件保存在 data/，生成结果保存在 dist/。如果只需要元数据，可跳过 ZIP 下载，使用 bluerose build。这样会缺少通过 FBI 压缩包核对补齐的两条文件索引。单文件下载前可使用 --dry-run 估算大小。下载中断后重新运行原命令即可。

代码采用 MIT 协议。数据来源为美国国家档案馆，原始文件请遵守各条目的使用条件。本项目独立运作，未获得政府背书。
