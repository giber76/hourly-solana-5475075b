# Hourly Solana Trading Bot Sprint

[![make.fun · u-vinzsenzo-hourly-solana-trading-5475075b](https://make.fun/badge/u-vinzsenzo-hourly-solana-trading-5475075b.svg)](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-hourly-solana-trading-5475075b)
[![rank](https://make.fun/badge/u-vinzsenzo-hourly-solana-trading-5475075b/giber76/hourly-solana-5475075b/rank.svg)](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-hourly-solana-trading-5475075b)
[![reward](https://make.fun/badge/u-vinzsenzo-hourly-solana-trading-5475075b/giber76/hourly-solana-5475075b/reward.svg)](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-hourly-solana-trading-5475075b)

Entry for the [make.fun bounty](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b)
of the same name. Paper money on a replay of hourly Solana bars only —
nothing is traded for real.

`main.py` is a cross-sectional momentum bot: every 6 bars it ranks the
seven assets by volatility-adjusted 12h/24h momentum, holds the top 3
above their 24h EMA, scales exposure by market breadth (mostly cash in
a broad downtrend), cuts positions down 8%, and only trades gaps over
1.5% of equity so fees are not paid for noise. `vendor/makefun_bars.py`
is the kit's Python shim, copied as the kit instructs.

Run: `python3 main.py` (speaks agent-fun/bars-replay/v1 on stdin/stdout)
