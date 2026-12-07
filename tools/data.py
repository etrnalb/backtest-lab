#!/usr/bin/env python3
"""
Market data for the lab: download ONCE, keep forever, update only when you ask (standard library only).

  python tools/data.py get SPY QQQ IWM                 # daily bars from 2010 (Yahoo Finance, no key needed)
  python tools/data.py get SPY --timeframe 15Min       # intraday bars from 2016 (Alpaca, free key in .env)
  python tools/data.py get AAPL MSFT --timeframe 5Min --end 2022-12-31   # stop at a date (keeps the 2023+ vault unread, saves disk)
  python tools/data.py update                          # add the newest bars to EVERY saved file
  python tools/data.py update SPY QQQ                  # ... or just these
  python tools/data.py list                            # what's saved, first/last date
  python tools/data.py check                           # test Yahoo + Alpaca access

Sources
  Daily  (1Day):  Yahoo Finance chart API - split + dividend adjusted, from DAILY_START. No account.
                  Unofficial and occasionally rate-limited: the tool waits and retries.
  Intraday:       Alpaca Market Data (free plan) - 1Min/5Min/15Min/30Min/1Hour, adjusted, from 2016.
                  Needs ALPACA_API_KEY_ID / ALPACA_API_SECRET_KEY in .env (free paper account).

Files: lab/data/<timeframe>/<SYMBOL>.csv with columns t,o,h,l,c,v (t = UTC ISO time).
Once a file exists it is NEVER re-downloaded automatically. Ticker style: BRK.B (converted for Yahoo).
"""
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "lab" / "data"
DAILY_START = "2010-01-01"
INTRADAY_START = "2016-01-01"
END_CAP = None          # set by --end YYYY-MM-DD: stop intraday downloads at the end of that day (keeps 2023+ out of the vault, saves disk)
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) backtest-lab/1.0", "Accept": "application/json"}


# ---------------- http ----------------
def http_json(url, headers, tries=6):
    last = None
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}: {e.read().decode(errors='replace')[:200]}"
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(min(60, 3 * 2 ** attempt))
                continue
            raise RuntimeError(last)
        except urllib.error.URLError as e:
            last = str(e)
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"Gave up after {tries} tries: {last}")


# ---------------- Yahoo (daily) ----------------
def yahoo_daily(symbol, start, end=None):
    ysym = symbol.replace(".", "-")
    p1 = int(datetime.fromisoformat(start).replace(tzinfo=timezone.utc).timestamp())
    p2 = int((end or datetime.now(timezone.utc) + timedelta(days=1)).timestamp())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(ysym)}?"
           + urllib.parse.urlencode({"period1": p1, "period2": p2, "interval": "1d",
                                     "events": "div,split", "includeAdjustedClose": "true"}))
    res = (http_json(url, UA).get("chart") or {}).get("result")
    if not res:
        raise RuntimeError(f"Yahoo has no data for {symbol}")
    r = res[0]
    ts = r.get("timestamp") or []
    q = r["indicators"]["quote"][0]
    adj = (r["indicators"].get("adjclose") or [{}])[0].get("adjclose") or q["close"]
    rows = []
    for i, t in enumerate(ts):
        o, h, l, c, v, a = q["open"][i], q["high"][i], q["low"][i], q["close"][i], q["volume"][i], adj[i]
        if None in (o, h, l, c, a) or c <= 0:
            continue
        f = a / c                                    # split + dividend adjustment for this day
        day = datetime.fromtimestamp(t, timezone.utc).date()
        stamp = f"{day.isoformat()}T05:00:00Z"       # same calendar day in New York in any season
        rows.append([stamp, round(o * f, 4), round(h * f, 4), round(l * f, 4), round(a, 4), int(v or 0)])
    return rows


# ---------------- Alpaca (intraday) ----------------
def alpaca_headers():
    env = {}
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    kid = os.environ.get("ALPACA_API_KEY_ID") or env.get("ALPACA_API_KEY_ID")
    sec = os.environ.get("ALPACA_API_SECRET_KEY") or env.get("ALPACA_API_SECRET_KEY")
    if not kid or not sec:
        raise RuntimeError("Intraday data needs ALPACA_API_KEY_ID / ALPACA_API_SECRET_KEY in .env "
                           "(free Alpaca paper account > API Keys).")
    return {"APCA-API-KEY-ID": kid, "APCA-API-SECRET-KEY": sec, "Accept": "application/json"}


def alpaca_bars(symbol, timeframe, start):
    end = (datetime.now(timezone.utc) - timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
    if END_CAP:
        end = min(end, f"{END_CAP}T23:59:59Z")
    start_iso = start if "T" in start else f"{start}T00:00:00Z"
    rows, token, hdr = [], None, alpaca_headers()
    feed = "sip"
    while True:
        p = {"symbols": symbol, "timeframe": timeframe, "start": start_iso, "end": end, "adjustment": "all",
             "feed": feed, "limit": 10000, "sort": "asc"}
        if token:
            p["page_token"] = token
        try:
            d = http_json("https://data.alpaca.markets/v2/stocks/bars?" + urllib.parse.urlencode(p), hdr)
        except RuntimeError as e:
            if feed == "sip" and not rows:
                print(f"  {symbol}: full-market feed refused ({e}); using IEX feed")
                feed = "iex"
                continue
            raise
        for b in (d.get("bars") or {}).get(symbol, []):
            rows.append([b["t"], b["o"], b["h"], b["l"], b["c"], b["v"]])
        token = d.get("next_page_token")
        if not token:
            return rows
        time.sleep(0.31)                                 # free plan: 200 requests/minute


# ---------------- cache ----------------
def path_for(symbol, timeframe):
    return DATA / timeframe / f"{symbol.upper()}.csv"


def read_rows(path):
    with open(path) as f:
        r = csv.reader(f)
        next(r, None)
        return [row for row in r if row]


def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t", "o", "h", "l", "c", "v"])
        w.writerows(rows)
    tmp.replace(path)


def fetch(symbol, timeframe, start):
    if timeframe == "1Day":
        return yahoo_daily(symbol, start)
    return alpaca_bars(symbol, timeframe, start)


def download(symbol, timeframe="1Day"):
    """Return the saved file; download only if it doesn't exist yet. Never refreshes on its own."""
    symbol = symbol.upper()
    out = path_for(symbol, timeframe)
    if out.exists():
        return out
    start = DAILY_START if timeframe == "1Day" else INTRADAY_START
    rows = fetch(symbol, timeframe, start)
    if not rows:
        raise SystemExit(f"No data for {symbol} ({timeframe}). Check the ticker.")
    write_rows(out, rows)
    print(f"  saved {symbol} {timeframe}: {len(rows):,} bars {rows[0][0][:10]} -> {rows[-1][0][:10]}")
    time.sleep(1.0 if timeframe == "1Day" else 0.3)
    return out


def update(symbol, timeframe):
    """Append bars newer than the saved file (re-reads the last 10 days to fix any partial day)."""
    out = path_for(symbol, timeframe)
    if not out.exists():
        return download(symbol, timeframe)
    rows = read_rows(out)
    last = datetime.fromisoformat(rows[-1][0].replace("Z", "+00:00"))
    since = (last - timedelta(days=10)).strftime("%Y-%m-%d")
    new = fetch(symbol, timeframe, since)
    if timeframe == "1Day" and new:
        # dividends re-scale Yahoo's whole adjusted history; if the overlap moved, re-download everything
        old = {r[0]: float(r[4]) for r in rows[-15:]}
        moved = [abs(float(n[4]) / old[n[0]] - 1) for n in new if n[0] in old]
        if moved and max(moved) > 0.0005:
            write_rows(out, fetch(symbol, timeframe, DAILY_START))
            print(f"  {symbol}: new dividend/split adjustment -> re-saved full history")
            return out
    keep = [r for r in rows if r[0] < (new[0][0] if new else "9999")]
    write_rows(out, keep + new)
    print(f"  {symbol} {timeframe}: now through {(keep + new)[-1][0][:10]}")
    time.sleep(1.0 if timeframe == "1Day" else 0.3)
    return out


def saved():
    for d in sorted(DATA.glob("*")):
        if d.is_dir():
            for f in sorted(d.glob("*.csv")):
                yield d.name, f.stem, f


if __name__ == "__main__":
    a = sys.argv[1:]
    tf = a[a.index("--timeframe") + 1] if "--timeframe" in a else "1Day"
    if "--end" in a:
        END_CAP = a[a.index("--end") + 1]
    syms = [s for s in a[1:] if not s.startswith("--") and s not in (tf, END_CAP)]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
    elif a[0] == "get":
        for s in syms:
            try:
                download(s, tf)
            except Exception as e:
                print(f"  {s}: FAILED - {e}")
    elif a[0] == "update":
        targets = [(tf, s) for s in syms] if syms else [(t, s) for t, s, _ in saved()]
        for t, s in targets:
            try:
                update(s, t)
            except Exception as e:
                print(f"  {s}: FAILED - {e}")
    elif a[0] == "list":
        for t, s, f in saved():
            rows = read_rows(f)
            print(f"  {t:<6} {s:<6} {len(rows):>8,} bars  {rows[0][0][:10]} -> {rows[-1][0][:10]}")
    elif a[0] == "check":
        try:
            r = yahoo_daily("SPY", "2024-01-02", datetime(2024, 1, 10, tzinfo=timezone.utc))
            print(f"Yahoo daily: OK ({len(r)} bars)")
        except Exception as e:
            print(f"Yahoo daily: FAILED - {e}")
        try:
            r = alpaca_bars("SPY", "1Hour", "2024-01-02T00:00:00Z")[:5]
            print("Alpaca intraday: OK" if r else "Alpaca intraday: no rows")
        except Exception as e:
            print(f"Alpaca intraday: not set up ({e})")
    else:
        print(__doc__)
