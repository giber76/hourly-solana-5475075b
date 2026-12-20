"""Hourly Solana paper-trading bot (agent-fun/bars-replay/v1).

Paper money on a replay only; nothing is traded for real.

Strategy: cross-sectional momentum with a trend filter and breadth-scaled
exposure, rebalanced every 6 hourly bars.

- Score each asset by its 12h and 24h returns, divided by its recent
  hourly volatility, so a calm riser outranks a jumpy one.
- Hold the top 3 assets that are above their 24h EMA, up to the 25%
  per-asset weight cap, but scale total exposure by market breadth
  (the share of assets with a positive score): full size in a broad
  uptrend, a single small position when nothing is rising, so a
  downtrend is mostly sat out in cash instead of ridden down.
- Between rebalances, cut any position down 8% from its cost.
- Trade only when the gap to target exceeds 1.5% of equity, so fees
  (10 bps + 5 bps slippage each way) are not paid for noise.
"""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

REBALANCE_EVERY = 6
MIN_HISTORY = 13
STOP_LOSS = 0.92
MIN_TRADE_FRACTION = 0.015
MAX_SLIPPAGE_BPS = 100

closes = {}
traded_bars = 0


def ema(values, span):
    k = 2.0 / (span + 1)
    out = values[0]
    for v in values[1:]:
        out += k * (v - out)
    return out


def score(history):
    """Volatility-adjusted 12h/24h momentum, or None without history."""
    if len(history) < MIN_HISTORY:
        return None
    ret12 = history[-1] / history[-13] - 1.0
    ret24 = history[-1] / history[-25] - 1.0 if len(history) >= 25 else ret12
    rets = [history[i] / history[i - 1] - 1.0 for i in range(max(1, len(history) - 24), len(history))]
    mean = sum(rets) / len(rets)
    var = sum((r - mean) ** 2 for r in rets) / len(rets)
    vol = math.sqrt(var) if var > 0 else 1e-9
    return (0.6 * ret12 + 0.4 * ret24) / (vol * math.sqrt(12) + 0.002)


def on_batch(state, batch):
    global traded_bars
    for bar in batch["bars"]:
        closes.setdefault(bar["symbol"], []).append(float(bar["c"]))
    if state.warming_up:
        return []
    traded_bars += 1

    symbols = [s["symbol"] for s in state.hello["symbols"]]
    min_notional = int(state.hello["fees"]["min_notional_quote_units"])
    orders = []

    # Stop-loss between rebalances.
    stopped = set()
    for symbol, held in list(state.positions.items()):
        if held.cost > 0 and state.value(symbol, held.qty) < STOP_LOSS * held.cost:
            orders.append({"side": "sell", "symbol": symbol, "qty": held.qty,
                           "max_slippage_bps": MAX_SLIPPAGE_BPS})
            stopped.add(symbol)

    # Rebalance on a fixed 6-bar cadence; the first scored rebalance
    # lands once 13 closes exist (earlier ones find no scores and
    # simply hold cash, which also keeps warm-up history usable).
    if traded_bars % REBALANCE_EVERY != 1 or traded_bars < 2:
        return orders

    scored = []
    for symbol in symbols:
        history = closes.get(symbol, [])
        s = score(history)
        if s is None:
            continue
        above_trend = len(history) >= 24 and history[-1] > ema(history[-24:], 24)
        scored.append((s, symbol, above_trend))
    if not scored:
        return orders
    scored.sort(reverse=True)

    breadth = sum(1 for s, _, _ in scored if s > 0) / len(scored)
    picks = [(s, sym) for s, sym, trend in scored if trend][:3]
    if breadth == 0 or not picks:
        # Nothing rising: keep only a small toe-hold in the least-bad
        # asset so the bot stays active without riding a downtrend.
        targets = {scored[0][1]: 0.10}
    else:
        weight = min(0.25, 0.85 * breadth / len(picks) + 0.10)
        targets = {sym: weight for _, sym in picks}

    equity = state.equity
    # Sells first: exits and trims.
    for symbol, held in list(state.positions.items()):
        if symbol in stopped:
            continue
        value = state.value(symbol, held.qty)
        target_value = targets.get(symbol, 0.0) * equity
        if value - target_value > MIN_TRADE_FRACTION * equity:
            if target_value <= 0:
                orders.append({"side": "sell", "symbol": symbol, "qty": held.qty,
                               "max_slippage_bps": MAX_SLIPPAGE_BPS})
            else:
                sell_value = value - int(target_value)
                qty = held.qty * sell_value // value if value else 0
                if 0 < qty < held.qty and sell_value >= min_notional:
                    orders.append({"side": "sell", "symbol": symbol, "qty": qty,
                                   "max_slippage_bps": MAX_SLIPPAGE_BPS})
    # Buys: top up toward target, respecting cash and the weight cap.
    cash = state.cash
    for symbol, weight in targets.items():
        if symbol in stopped:
            continue
        held = state.positions.get(symbol)
        value = state.value(symbol, held.qty) if held else 0
        gap = int(weight * equity) - value
        room = state.weight_room(symbol)
        amount = min(gap, cash, room)
        if amount >= min_notional and gap > MIN_TRADE_FRACTION * equity:
            orders.append({"side": "buy", "symbol": symbol,
                           "notional_quote_units": amount,
                           "max_slippage_bps": MAX_SLIPPAGE_BPS})
            cash -= amount
    return orders[: state.hello["caps"]["max_orders_per_bar"]]


if __name__ == "__main__":
    makefun_bars.run(on_batch)
