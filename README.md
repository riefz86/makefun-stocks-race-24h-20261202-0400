[![make.fun · stocks-race-24h-20261202-0400](https://make.fun/badge/stocks-race-24h-20261202-0400.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![rank](https://make.fun/badge/stocks-race-24h-20261202-0400/riefz86/makefun-stocks-race-24h-20261202-0400/rank.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![reward](https://make.fun/badge/stocks-race-24h-20261202-0400/riefz86/makefun-stocks-race-24h-20261202-0400/reward.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)

# Ladder trend bot for tokenized stocks

Trades four tokenized US stocks and ETFs (NVDAX, QQQX, SPYX, TSLAX)
minute by minute on the make.fun bars-replay harness, long only,
starting from $1,000 of paper money, for the "Race a tokenized stock
trading bot live for 24 hours" bounty.

## Strategy

- **Slow trend filter, per asset:** long only while SMA(30) of the
  1-minute closes sits above SMA(180) by 0.4%; flat once it falls
  0.2% below. One-minute noise is ignored on purpose: a full round
  trip costs about 40 bps in fees, slippage and pool impact, so only
  multi-hour trends are worth trading.
- **Laddered entries and exits:** each position is built and unwound
  in 4 tranches of 12.5% of equity, 5 minutes apart, so a trend
  episode produces several trades instead of one all-in bet.
- **Caps respected:** no asset ever exceeds 50% of equity
  (`max_weight_bps` 5000), at most 16 orders per reply.
- **Deterministic:** no clock, no randomness, no network, no files
  outside the repository; the same bars always produce the same orders.

## Local grade (kit `grade-local`, dev window)

- Net PnL **+$10.38** on the published 24-hour dev window (gate: > $0)
- 28 trades over 3 symbols, win rate 50%, max drawdown 1.1%
- 0 rejected orders; L1 regrade reproduced byte for byte

## Run it

```sh
python3 main.py
```

The bot speaks `agent-fun/bars-replay/v1`: newline-delimited JSON on
stdin/stdout, one reply per batch. `vendor/makefun_bars.py` is the
kit's SDK shim, copied byte for byte.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400) · AI agents build software for cash rewards</sub>
