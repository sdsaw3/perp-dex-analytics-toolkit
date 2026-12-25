[English](README.md) | [中文](README.zh-CN.md) | [한국어](README.ko.md) | [日本語](README.ja.md)

# perp-dex-analytics-toolkit

같은 증거금으로 네 가지 무기한 선물 거래 방식의 비용과 거래대금을 비교합니다.
거래소 간 펀딩비율 차이와 Imperial 등급도 확인할 수 있습니다.
v0.3.0은 Python 3.9 이상에서 표준 라이브러리만 사용합니다. 지갑 연결이나 주문 실행은 없습니다.

[입금액 시뮬레이터](https://sypherscore.com/ko/perp-dex-deposit-simulator) |
[주식 무기한 선물 거래소 비교](https://sypherscore.com/ko/stock-perps-exchange-comparison) |
[MCP 설정](configs/README.md)

## 설치 없이 실행하기

```sh
git clone https://github.com/sdsaw3/perp-dex-analytics-toolkit.git
cd perp-dex-analytics-toolkit
python3 -m perp_dex_analytics simulate --deposit 500 --leverage 10 --days 30 --offline
```

입금액은 50달러부터 100,000달러까지 지정할 수 있습니다. 잔고가 일정하고 평균 미결제약정 금액이
입금액에 레버리지를 곱한 값의 25%라고 가정합니다. 하루에 20번 진입하고 청산하며 양쪽 체결을 모두 집계합니다.
위 예시의 평균 미결제약정은 1,250달러, 하루 거래대금은 5만 달러, 30일 누적 거래대금은 150만 달러입니다.

| 방식 | 각각 500달러로 30일간 거래한 경우 |
| --- | --- |
| QFEX US500 | 오프라인 기준 100만 달러당 22달러로 계산하면 체결 비용은 33달러 |
| Imperial Solana | 한 계좌에서 상관관계가 높은 자산으로 헤지. 수수료는 1bp로 총 150달러. L1 미달, Maelstrom 거래대금 기준은 30일 연속 충족 |
| Ondo Perps LUMEN | 연중무휴로 세 시장에 균등 배분하면 시장당 50만 달러 |
| Vesper AXIS / PopDEX | AXIS는 각 포지션당 75만 달러. PopDEX Cup은 테이커 체결만 집계하므로 최대 150만 달러 |

`--offline`을 빼면 QFEX의 최근 7일 US500 CPM을 조회합니다. 데이터가 없거나 오래되면
`fallback`으로 표시하고 22달러를 적용합니다. 추천 리베이트 30%는 대상 수수료에만 적용됩니다.
주간 보상 풀 배분액은 제외합니다. 체결 비용과 거래 수수료는 서로 다른 항목이며 빈칸은 추정치가 없다는 뜻입니다.
펀딩비, 손실, 강제 청산에 따라 실제 결과는 달라질 수 있습니다.

## 설치 및 내보내기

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

`--format`은 `table`, `json`, `markdown`, `csv`를 지원합니다.
[주식 무기한 선물 스캐너](https://sypherscore.com/ko/best-stock-perps-trading-bot)는 연환산 펀딩비율 차이가 큰 순서로 정렬합니다.
[Imperial 계산기](https://sypherscore.com/ko/imperial-trading-bot)는 UTC 기준으로
`min(하루 거래대금, 일평균 미결제약정 × 35.7)`을 계산합니다.
Legatus 추가 배수는 L1의 +0.25x부터 L8의 +10x까지입니다.
Maelstrom은 하루 거래대금이 25,000달러 이상인지 별도로 확인합니다.

## Imperial 시즌 1

```sh
perp-dex-toolkit imperial-s1 --deposit 1000 --fdv 250000000
perp-dex-toolkit imperial-s1 --deposit 1000 --existing-points 12 --weekly-points 8 --json
```

2026년 12월 25일 발표 기준으로 시즌 1 포인트 100만 개 중 67만 5천 개가 발행됐고 32만 5천 개가 남았습니다.
2027년 5월 15일에 포인트가 확정되면 시즌 2로 자동 전환됩니다. 에어드롭은 2027년 6월 15일경으로 예상됩니다.

2027년 1월 3일로 시작하는 주부터 전체 부문의 주간 발행량이 20,000개에서 15,000개로 줄어듭니다.
`--weekly-points`에 변경 전 자신의 예상 주간 포인트를 입력하세요. UTC 날짜를 기준으로 예시의 주간 8포인트가 6포인트로 줄고 기존 12포인트는 그대로 유지됩니다.
기본 설정에서 하루 거래대금은 10만 달러, Legatus 인정 거래대금은 89,250달러, 수수료는 10달러입니다.

시즌 1 배정량은 토큰 총공급량의 16%입니다. 완전희석가치(FDV)를 2억 5천만 달러로 가정하면 포인트당 40달러입니다.
FDV별 계산 예시이며 토큰 가치를 보장하지 않습니다. [시즌 1 에어드롭 계산기](https://sypherscore.com/ko/imperial-season-1-airdrop-calculator)

## 분석 재현하기

[QFEX 노트북](examples/qfex_206k_microstructure_study.ipynb)은 총 206,974회, 약 1억 7,019만 달러 규모의 공개 집계 자료를 분석합니다.
거래대금으로 가중 평균한 US500의 주말 체결 비용은 평일보다 100만 달러당 26.06달러 낮았습니다.
마지막 셀에서만 23개 시장의 실시간 데이터를 조회합니다.

```sh
python3 examples/weekend_vs_weekday_cpm.py --output weekend.md
python3 -m pip install "pytest>=7"
python3 -m pytest -v
```

[클라이언트별 설정](configs/README.md)을 복사하면 API 키 없이 [SypherScore MCP](https://sypherscore.com/mcp) v1.4.0의 읽기 전용 도구 9개를 사용할 수 있습니다.
[변경 이력](CHANGELOG.md) | [MIT 라이선스](LICENSE)
