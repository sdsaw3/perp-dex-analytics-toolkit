[English](README.md) | [中文](README.zh-CN.md) | [한국어](README.ko.md) | [日本語](README.ja.md)

# perp-dex-analytics-toolkit

用同一笔保证金比较四种永续合约执行模式，查询跨平台资金费率差，估算 Imperial 等级。
v0.2.0 支持 Python 3.9 及以上版本，运行时只用标准库。无需连接钱包，也不会下单。

[在线模拟](https://sypherscore.com/zh/perp-dex-deposit-simulator) |
[股票永续合约交易所对比](https://sypherscore.com/zh/stock-perps-exchange-comparison) |
[MCP 配置](configs/README.md)

## 先跑一次离线模拟

```sh
git clone https://github.com/sdsaw3/perp-dex-analytics-toolkit.git
cd perp-dex-analytics-toolkit
python3 -m perp_dex_analytics simulate --deposit 500 --leverage 10 --days 30 --offline
```

入金范围为 50 至 100,000 美元。模型假设保证金不变，平均持仓名义价值为入金金额乘以杠杆的 25%。
每天开平仓 20 次，每次开仓和平仓各计一次成交。上例的平均持仓为 1,250 美元，日成交额为 50,000 美元，30 天合计 150 万美元。

| 模式 | 同一笔资金分别运行 30 天的估算 |
| --- | --- |
| QFEX US500 | 离线按每百万美元 22 美元计算，执行成本为 33 美元 |
| Imperial Solana | 单账户相关资产对冲，按 1 个基点收取 150 美元手续费。未达到 L1，连续 30 天满足 Maelstrom 成交额门槛 |
| Ondo Perps LUMEN | 全天候交易，平均分配到三个市场，每个市场成交 50 万美元 |
| Vesper AXIS / PopDEX | AXIS 两腿各 75 万美元。PopDEX Cup 只计吃单成交额，上限为 150 万美元 |

去掉 `--offline` 即可读取 QFEX 最近 7 天的 US500 CPM。数据缺失或过期时使用 22 美元，并标记为 `fallback`。
30% 的推荐返佣仅适用于符合条件的手续费。模拟不计每周奖励池分成。执行成本和手续费口径不同，空值表示缺少估算。
资金费用、亏损和强平都会影响实际结果。

## 安装和导出

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
perp-dex-analytics simulate --deposit 500 --offline --format csv > comparison.csv
perp-stock-scanner --category stock --limit 5
imperial-legatus --target-tier 1 --leverage 24
perp-cpm-calc --volume-m 2 --cpm 24 --saas-monthly 149
```

`--format` 支持 `table`、`json`、`markdown` 和 `csv`。
[股票永续合约扫描器](https://sypherscore.com/zh/best-stock-perps-trading-bot)按年化资金费率差排序。
[Imperial 计算器](https://sypherscore.com/zh/imperial-trading-bot)按 UTC 日计算有效成交额
`min(日成交额, 日均持仓额 × 35.7)`。Legatus 从 L1 的 +0.25x 到 L8 的 +10x。
Maelstrom 单独检查每日成交额是否达到 25,000 美元。

## 复现研究

[QFEX 笔记本](examples/qfex_206k_microstructure_study.ipynb)分析了 206,974 轮交易的公开汇总数据，总成交额约 1.7019 亿美元。
按成交额加权后，US500 周末每百万美元的执行成本比工作日低 26.06 美元。最后一个单元格单独查询 23 个市场的实时数据。

```sh
python3 examples/weekend_vs_weekday_cpm.py --output weekend.md
python3 -m pip install "pytest>=7"
python3 -m pytest -v
```

[复制客户端配置](configs/README.md)即可接入 [SypherScore MCP](https://sypherscore.com/mcp) v1.4.0 的 9 个只读工具，无需 API 密钥。
[更新记录](CHANGELOG.md) | [MIT 许可](LICENSE)
