import json
from datetime import datetime
import yfinance as yf

SECTORS = {
    "Energy - Transformers": ["VOLTAMP.NS", "TARIL.NS", "SHILCHAR.NS", "INDOTECH.NS"],
    "CNC Machines": ["JYOTICNC.NS", "MACPOWER.NS", "LOKESHMACH.NS"],
    "Pharma - API & Formulations": ["DIVISLAB.NS", "IPCALAB.NS", "GRANULES.NS", "LAURUSLABS.NS"],
    "EMS - Contract Manufacturing": ["DIXON.NS", "KAYNES.NS", "SYRMA.NS"],
    "Chemicals - Amines": ["ALKYLAMINE.NS", "BALAMINES.NS"],
    "Defence & Aerospace": ["BEL.NS", "HAL.NS", "MAZDOCK.NS", "UNIMECH.NS"]
}

WATCHLIST_PEAD = [
    "WHEELS.NS", "CYIENTDLM.NS", "SUBEXLTD.NS", "SHANTIGEAR.NS",
    "BEL.NS", "DIXON.NS", "KAYNES.NS", "VOLTAMP.NS"
]

def get_pct_change(hist, days):
    if len(hist) <= days:
        return 0.0
    start = hist["Close"].iloc[-days - 1]
    end = hist["Close"].iloc[-1]
    return round(((end - start) / start) * 100, 2)

def build_live_json():
    nifty = yf.Ticker("^CRSLDX").history(period="6mo")
    nifty_3m = get_pct_change(nifty, 63) if not nifty.empty else 5.0

    sector_output = []
    for sec_name, symbols in SECTORS.items():
        stocks_list = []
        sec_3m_returns = []
        sec_1d_returns = []

        for sym in symbols:
            try:
                tk = yf.Ticker(sym)
                hist = tk.history(period="6mo")
                if hist.empty or len(hist) < 20:
                    continue
                r_3m = get_pct_change(hist, 63)
                r_1d = get_pct_change(hist, 1)
                price = round(hist["Close"].iloc[-1], 2)
                mcap = round((tk.fast_info.market_cap or 0) / 1e7, 0)

                sec_3m_returns.append(r_3m)
                sec_1d_returns.append(r_1d)
                stocks_list.append({
                    "name": sym.replace(".NS", ""),
                    "sym": sym.replace(".NS", ""),
                    "mcap": f"{int(mcap):,}",
                    "price": f"₹{price:,}",
                    "chg": f"{r_1d:+.2f}%"
                })
            except Exception:
                continue

        if sec_3m_returns:
            avg_3m = round(sum(sec_3m_returns) / len(sec_3m_returns), 2)
            avg_1d = round(sum(sec_1d_returns) / len(sec_1d_returns), 2)
            step = avg_3m / 4
            norm_series = [round(100 + step * i, 1) for i in range(5)]
            sector_output.append({
                "name": sec_name,
                "ret": f"{avg_3m:+.2f}%",
                "today": f"{avg_1d:+.2f}%",
                "stocksCount": len(stocks_list),
                "data": norm_series,
                "niftyCurve": [round(100 + (nifty_3m / 4) * i, 1) for i in range(5)],
                "stocks": stocks_list
            })

    pead_output = []
    for sym in WATCHLIST_PEAD:
        try:
            tk = yf.Ticker(sym)
            info = tk.info
            hist = tk.history(period="3mo")
            if hist.empty:
                continue
            cur_pe = round(info.get("trailingPE") or 0, 1)
            fwd_pe = round(info.get("forwardPE") or cur_pe, 1)
            r_3m = get_pct_change(hist, 60)
            r_1d = get_pct_change(hist, 1)
            pe_compression = round(((cur_pe - fwd_pe) / cur_pe) * 100, 0) if cur_pe > 0 else 0

            pead_output.append({
                "company": info.get("shortName", sym.replace(".NS", "")),
                "score": int(pe_compression),
                "date": datetime.now().strftime("%d/%m/%Y"),
                "curPE": cur_pe,
                "fwdPE": fwd_pe,
                "ret": f"{r_3m:+.2f}%",
                "daily": f"{r_1d:+.2f}%"
            })
        except Exception:
            continue

    above_200 = 0
    total_checked = 0
    for sym in WATCHLIST_PEAD:
        h = yf.Ticker(sym).history(period="1y")
        if len(h) > 200:
            total_checked += 1
            if h["Close"].iloc[-1] > h["Close"].rolling(200).mean().iloc[-1]:
                above_200 += 1
    breadth_pct = round((above_200 / max(total_checked, 1)) * 100, 1)
    regime = "BULL" if breadth_pct > 65 else ("DULL" if breadth_pct > 40 else "BEAR")

    payload = {
        "lastUpdated": datetime.now().strftime("%d %b %Y, %I:%M %p IST"),
        "marketMood": {
            "regime": regime,
            "breadth200DMA": f"{breadth_pct}%",
            "nifty3M": f"{nifty_3m:+.2f}%"
        },
        "sectors": sorted(sector_output, key=lambda x: float(x["ret"].replace("%", "")), reverse=True),
        "pead": sorted(pead_output, key=lambda x: x["score"], reverse=True)
    }

    with open("data.json", "w") as f:
        json.dump(payload, f, indent=2)

if __name__ == "__main__":
    build_live_json()
