[English](README.md) | [中文](README.zh-CN.md) | [한국어](README.ko.md) | [日本語](README.ja.md)

# perp-dex-analytics-toolkit

同じ証拠金で4つの無期限先物の取引方法を比較し、取引所間の資金調達率の差や Imperial の到達ランクを確認できます。
v0.3.0 は Python 3.9 以上の標準ライブラリだけで動作します。ウォレット接続や発注は行いません。

[入金額シミュレーター](https://sypherscore.com/ja/perp-dex-deposit-simulator) |
[株式の無期限先物取引所を比較](https://sypherscore.com/ja/stock-perps-exchange-comparison) |
[MCP 設定](configs/README.md)

## インストールせずに試す

```sh
git clone https://github.com/sdsaw3/perp-dex-analytics-toolkit.git
cd perp-dex-analytics-toolkit
python3 -m perp_dex_analytics simulate --deposit 500 --leverage 10 --days 30 --offline
```

入金額は50ドルから10万ドルまで指定できます。残高を一定とし、入金額にレバレッジを掛けた金額の25%を平均建玉額とします。
1日20往復で、新規と決済の約定をそれぞれ1回ずつ数えます。上の例では平均建玉額が1,250ドル、1日の取引高が5万ドル、30日間の累計が150万ドルです。

| 取引方法 | それぞれ500ドルで30日間運用した場合 |
| --- | --- |
| QFEX US500 | オフラインの基準値は取引高100万ドル当たり22ドル。執行コストは33ドル |
| Imperial Solana | 単一口座で相関の高い銘柄を組み合わせてヘッジ。手数料は1bpで計150ドル。L1未達、Maelstrom の取引高条件は30日連続で達成 |
| Ondo Perps LUMEN | 24時間365日、3市場に均等配分すると各市場の取引高は50万ドル |
| Vesper AXIS / PopDEX | AXIS は片側75万ドル。PopDEX Cup はテイカー約定のみが対象で最大150万ドル |

`--offline` を外すと QFEX の US500 の直近7日間の CPM を取得します。データが欠けている場合や古い場合は
`fallback` と表示し、22ドルを使います。紹介リベートの30%は対象手数料にのみ適用されます。
週間報酬プールの分配額は含めません。執行コストと取引手数料は別の費目です。空欄は見積もりがないことを示します。
資金調達料や損失、強制決済によって実際の取引高は変わります。

## インストールと出力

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

`--format` で `table`、`json`、`markdown`、`csv` を選べます。
[株式の無期限先物スキャナー](https://sypherscore.com/ja/best-stock-perps-trading-bot)は年率換算した資金調達率の差が大きい順に表示します。
[Imperial 計算機](https://sypherscore.com/ja/imperial-trading-bot)は UTC 日ごとに
`min(1日の取引高, 平均建玉額 × 35.7)` を算出します。Legatus の加算倍率は L1 の +0.25x から L8 の +10x までです。
Maelstrom は1日の取引高が25,000ドル以上かどうかを別に判定します。

## Imperial シーズン1

```sh
perp-dex-toolkit imperial-s1 --deposit 1000 --fdv 250000000
perp-dex-toolkit imperial-s1 --deposit 1000 --existing-points 12 --weekly-points 8 --json
```

2026年12月25日の発表時点で、シーズン1の100万ポイントのうち67万5,000ポイントが発行済みで、残りは32万5,000ポイントです。
2027年5月15日にポイントが確定し、自動的にシーズン2へ移行します。エアドロップは2027年6月15日ごろの予定です。

2027年1月3日の週から、全枠の週間発行総数が20,000ポイントから15,000ポイントに減ります。
`--weekly-points` には変更前の自分の週間獲得見込みを指定します。UTC の日付を基準に、上の例では週8ポイントが6ポイントに減り、保有済みの12ポイントは変わりません。
初期設定では1日の取引高は10万ドル、Legatus の対象取引高は89,250ドル、手数料は10ドルです。

シーズン1への配分はトークン総供給量の16%です。完全希薄化後評価額（FDV）を2億5,000万ドルと仮定すると、1ポイント当たり40ドルです。
FDV 別の試算であり、トークンの価値を保証するものではありません。[シーズン1エアドロップ計算機](https://sypherscore.com/ja/imperial-season-1-airdrop-calculator)

## 分析を再現する

[QFEX ノートブック](examples/qfex_206k_microstructure_study.ipynb)では、206,974往復、総取引高約1億7,019万ドルの公開集計データを使います。
取引高で加重平均すると、US500 の週末の執行コストは平日より100万ドル当たり26.06ドル低くなりました。
最後のセルで23市場の最新データを取得します。

```sh
python3 examples/weekend_vs_weekday_cpm.py --output weekend.md
python3 -m pip install "pytest>=7"
python3 -m pytest -v
```

[クライアント別の設定](configs/README.md)をコピーすると、[SypherScore MCP](https://sypherscore.com/mcp) v1.4.0 の読み取り専用ツール9個を API キーなしで利用できます。
[変更履歴](CHANGELOG.md) | [MIT ライセンス](LICENSE)
