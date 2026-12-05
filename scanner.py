import os
import yfinance as yf
import pandas as pd

def scan_stocks(stocks, benchmark, period_1, period_2, interval, lookback, strict_mode):
    data = yf.download(stocks + [benchmark], period=lookback, interval=interval, progress=False)["Close"]

    if benchmark not in data.columns:
        print(f"Error: Benchmark {benchmark} data could not be downloaded.")
        return []

    bench_close = data[benchmark]
    results = []
    min_bars = max(period_1, period_2) + 2

    for stock in stocks:
        if stock not in data.columns:
            continue

        df = pd.DataFrame({"stock": data[stock], "bench": bench_close}).dropna()
        if len(df) < min_bars:
            continue

        rp = df["stock"] / df["bench"]
        rs1 = ((rp / rp.rolling(period_1).mean()) - 1) * 100
        rs2 = ((rp / rp.rolling(period_2).mean()) - 1) * 100

        rs1_cross = (rs1.iloc[-2] <= 0) and (rs1.iloc[-1] > 0)
        rs2_cross = (rs2.iloc[-2] <= 0) and (rs2.iloc[-1] > 0)

        if strict_mode:
            matched = rs1_cross and rs2_cross
        else:
            matched = (rs1_cross and rs2.iloc[-1] > 0) or (rs2_cross and rs1.iloc[-1] > 0)

        if matched:
            results.append({
                "Stock": stock.replace(".NS", ""),
                "Close": round(df["stock"].iloc[-1], 2),
                f"RS({period_1})": round(rs1.iloc[-1], 2),
                f"RS({period_2})": round(rs2.iloc[-1], 2),
            })

    return results

if __name__ == "__main__":
    BENCHMARK = "^NSEI"
    STOCK_LIST = [
        "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "ICICIBANK.NS",
        "SBIN.NS", "BHARTIARTL.NS", "ITC.NS", "LT.NS", "AXISBANK.NS",
        "KOTAKBANK.NS", "HINDUNILVR.NS", "BAJFINANCE.NS", "MARUTI.NS", "SUNPHARMA.NS",
        "TITAN.NS", "ULTRACEMCO.NS", "ASIANPAINT.NS", "WIPRO.NS", "HCLTECH.NS"
    ]

    p1 = int(os.getenv("SHORT_PERIOD", "16"))
    p2 = int(os.getenv("LONG_PERIOD", "52"))
    interval = os.getenv("TIMEFRAME", "1wk")
    strict = os.getenv("STRICT_MODE", "false").lower() == "true"
    lookback = "2y" if interval == "1d" else "3y"

    matches = scan_stocks(STOCK_LIST, BENCHMARK, p1, p2, interval, lookback, strict)

    header = f"### RS({p1}) & RS({p2}) Zero-Line Crossover ({interval})\n\n"
    if matches:
        output = header + pd.DataFrame(matches).to_markdown(index=False)
    else:
        output = header + "No stocks matched the crossover criteria on the latest bar."

    print(output)

    # Write results to the GitHub Actions Summary page
    summary_file = os.getenv("GITHUB_STEP_SUMMARY")
    if summary_file:
        with open(summary_file, "a") as f:
            f.write(output + "\n")