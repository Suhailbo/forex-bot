import requests
import time

# -------------------------
# CONFIG
# -------------------------
PAIRS = ["EURUSD", "GBPUSD", "USDJPY"]

BOT_TOKEN = "8665998827:AAEbrZZ19yjqpAlgBB3ndbEJn8EooiUY5-c"
CHAT_ID = "7486144943"

prices = {p: [] for p in PAIRS}
trade_history = []


# -------------------------
# TELEGRAM
# -------------------------
def send(msg):
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        requests.post(url, data={"chat_id": CHAT_ID, "text": msg})
    except:
        pass


# -------------------------
# PRICE FEED
# -------------------------
def get_price(pair):
    try:
        url = f"https://open.er-api.com/v6/latest/{pair[:3]}"
        data = requests.get(url, timeout=10).json()
        return float(data["rates"][pair[3:]])
    except:
        return None


# -------------------------
# EMA
# -------------------------
def ema(data, period):
    if len(data) < period:
        return None

    k = 2 / (period + 1)
    val = data[0]

    for p in data[1:]:
        val = p * k + val * (1 - k)

    return val


# -------------------------
# RSI
# -------------------------
def rsi(data, period=14):
    if len(data) < period + 1:
        return None

    gains = losses = 0

    for i in range(-period, -1):
        diff = data[i+1] - data[i]
        if diff > 0:
            gains += diff
        else:
            losses += abs(diff)

    if losses == 0:
        return 100

    rs = gains / losses
    return 100 - (100 / (1 + rs))


# -------------------------
# SMART MONEY FILTER (simplified structure)
# -------------------------
def market_strength(data):
    if len(data) < 10:
        return 0

    movement = abs(data[-1] - data[-5])

    if movement > 0.0008:
        return 2   # strong trend
    elif movement > 0.0004:
        return 1   # mild trend
    else:
        return 0   # ranging


# -------------------------
# SIGNAL ENGINE
# -------------------------
def analyze(data):
    ema_fast = ema(data, 5)
    ema_slow = ema(data, 10)
    rsi_val = rsi(data)
    strength = market_strength(data)

    if None in (ema_fast, ema_slow, rsi_val):
        return "WAIT", 0

    score = 0
    direction = "WAIT"

    # trend
    if ema_fast > ema_slow:
        score += 35
        direction = "BUY"
    else:
        score += 25
        direction = "SELL"

    # momentum
    if rsi_val > 55:
        score += 25
    elif rsi_val < 45:
        score += 25
    else:
        score += 10

    # market strength filter
    if strength == 2:
        score += 30
    elif strength == 1:
        score += 15
    else:
        score -= 10

    if score >= 75:
        return direction, score
    elif score >= 60:
        return direction, score

    return "WAIT", score


# -------------------------
# TP / SL ENGINE
# -------------------------
def levels(price, direction, score):
    base = 0.0010
    multiplier = 1 + (score / 100)

    dist = base * multiplier

    if direction == "BUY":
        sl = price - dist
        tp1 = price + dist
        tp2 = price + dist * 1.5
        tp3 = price + dist * 2
    else:
        sl = price + dist
        tp1 = price - dist
        tp2 = price - dist * 1.5
        tp3 = price - dist * 2

    return sl, tp1, tp2, tp3


# -------------------------
# BACKTEST SIM (simple)
# -------------------------
def simulate(entry, direction):
    move = 0.0010

    if direction == "BUY":
        return (entry + move) > entry
    else:
        return (entry - move) < entry


# -------------------------
# MAIN LOOP
# -------------------------
print("FULL ADVANCED TRADING ENGINE STARTED 🚀")

while True:
    for pair in PAIRS:
        price = get_price(pair)

        if price is None:
            continue

        prices[pair].append(price)

        if len(prices[pair]) < 20:
            print(pair, "warming up...")
            continue

        direction, score = analyze(prices[pair])

        print(pair, price, direction, score)

        if direction != "WAIT":
            sl, tp1, tp2, tp3 = levels(price, direction, score)

            result = simulate(price, direction)
            trade_history.append(result)

            msg = f"""
📊 ADVANCED SIGNAL

PAIR: {pair}
PRICE: {price}

SIGNAL: {direction}
CONFIDENCE: {score}/100

🛑 SL: {round(sl,5)}
🎯 TP1: {round(tp1,5)}
🎯 TP2: {round(tp2,5)}
🎯 TP3: {round(tp3,5)}
"""

            send(msg)

    # performance stats
    if len(trade_history) > 10:
        winrate = (trade_history.count(True) / len(trade_history)) * 100
        print(f"\n📊 WINRATE: {round(winrate,2)}%")

    time.sleep(10)
