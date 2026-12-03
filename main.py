"""Ladder trend bot for make.fun stocks-race-24h-20261202-0400.

Strategy (built from the kit's dev window, bars-replay/v1):
  - Slow trend filter per asset: SMA(30) vs SMA(180) of 1-minute closes.
    Long only when fast > slow * 1.004; flat when fast < slow * 0.998.
  - Laddered entries/exits: 4 tranches of 12.5% of equity each, 5 minutes
    apart, so one trend episode produces several trades and the bot
    scales in/out instead of betting everything on one minute.
  - Per-symbol weight cap (50% of equity) is respected via the SDK's
    weight_room(); at most two assets held at once.
  - Deterministic: no clock, no randomness, no environment, no network.
    All state derives from the bars the harness sends.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOLS = ["NVDAX", "QQQX", "SPYX", "TSLAX"]
FAST = 30
SLOW = 180
BAND_IN = 0.004    # enter when fast > slow * (1 + BAND_IN)
BAND_OUT = 0.002   # exit when fast < slow * (1 - BAND_OUT)
FRAC = 0.5         # target weight per asset, as a fraction of equity
TRANCHES = 4
SPACING = 5        # minutes between tranches
MAX_SLIP_BPS = 100
MIN_NOTIONAL = 10_000_000  # $10 in USDC raw units


class TrendBot:
    def __init__(self):
        self.closes = {s: [] for s in SYMBOLS}
        self.fast_sum = {s: 0.0 for s in SYMBOLS}
        self.slow_sum = {s: 0.0 for s in SYMBOLS}
        # per-asset ladder state
        self.buy_left = {s: 0 for s in SYMBOLS}
        self.next_buy = {s: -1 for s in SYMBOLS}
        self.sell_left = {s: 0 for s in SYMBOLS}
        self.next_sell = {s: -1 for s in SYMBOLS}

    def on_batch(self, state, batch):
        if state.warming_up:
            return []
        # record this batch's closes
        for s in SYMBOLS:
            c = state.close(s)
            if c is None:
                continue
            hist = self.closes[s]
            hist.append(c)
            self.fast_sum[s] += c
            self.slow_sum[s] += c
            if len(hist) > FAST:
                self.fast_sum[s] -= hist[-FAST - 1]
            if len(hist) > SLOW:
                self.slow_sum[s] -= hist[-SLOW - 1]

        i = state.seq
        orders = []
        cash_left = state.cash
        for s in SYMBOLS:
            hist = self.closes[s]
            if len(hist) < SLOW:
                continue
            fast = self.fast_sum[s] / FAST
            slow = self.slow_sum[s] / SLOW
            sig_on = fast > slow * (1.0 + BAND_IN)
            sig_off = fast < slow * (1.0 - BAND_OUT)
            held = state.positions.get(s)
            inpos = held is not None and held.qty > 0

            if sig_on and not inpos and self.buy_left[s] == 0 and self.sell_left[s] == 0:
                self.buy_left[s] = TRANCHES
                self.next_buy[s] = i
            if sig_off and inpos and self.sell_left[s] == 0 and self.buy_left[s] == 0:
                self.sell_left[s] = TRANCHES
                self.next_sell[s] = i

            if self.buy_left[s] > 0 and i >= self.next_buy[s]:
                if sig_on:
                    target = state.equity * FRAC // TRANCHES
                    room = state.weight_room(s)
                    amt = min(target, room, cash_left)
                    if amt >= MIN_NOTIONAL:
                        orders.append({
                            "side": "buy",
                            "symbol": s,
                            "notional_quote_units": int(amt),
                            "max_slippage_bps": MAX_SLIP_BPS,
                        })
                        cash_left -= int(amt)
                    self.buy_left[s] -= 1
                    self.next_buy[s] = i + SPACING
                else:
                    self.buy_left[s] = 0

            if self.sell_left[s] > 0 and i >= self.next_sell[s]:
                if sig_off:
                    held = state.positions.get(s)
                    if held is not None and held.qty > 0:
                        # Last tranche clears the whole remainder: integer
                        # division over the tranches would otherwise leave
                        # a dust position that the flatten at the end must
                        # then sell at the final close.
                        if self.sell_left[s] == 1:
                            qty = held.qty
                        else:
                            qty = held.qty // self.sell_left[s]
                        if qty > 0:
                            orders.append({
                                "side": "sell",
                                "symbol": s,
                                "qty": int(qty),
                                "max_slippage_bps": MAX_SLIP_BPS,
                            })
                    self.sell_left[s] -= 1
                    self.next_sell[s] = i + SPACING
                else:
                    self.sell_left[s] = 0
        return orders


BOT = TrendBot()


def on_batch(state, batch):
    return BOT.on_batch(state, batch)


makefun_bars.run(on_batch)
