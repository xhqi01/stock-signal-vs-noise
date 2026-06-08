import os
import time
import smtplib
import requests
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
import yfinance as yf

load_dotenv()

# ── CONFIG ────────────────────────────────────────────────────────────────────
EMAIL_SENDER    = os.getenv("EMAIL_SENDER")
EMAIL_PASSWORD  = os.getenv("EMAIL_PASSWORD")
EMAIL_RECEIVER  = os.getenv("EMAIL_RECEIVER")
NEWS_API_KEY    = os.getenv("NEWS_API_KEY")

WATCHLIST = os.getenv("WATCHLIST", "AAPL,MSFT,NVDA,TSLA,AMD,META,GOOGL,AMZN").split(",")
WATCHLIST = [t.strip() for t in WATCHLIST]

VOLUME_THRESHOLD = float(os.getenv("VOLUME_THRESHOLD", "3.0"))
CHECK_INTERVAL   = int(os.getenv("CHECK_INTERVAL", "1800"))

# Sentiment keywords
POSITIVE_WORDS = [
    "surge", "jump", "rally", "beat", "record", "strong", "bullish",
    "upgrade", "buy", "growth", "profit", "exceed", "outperform",
    "partnership", "deal", "acquire", "launch", "breakthrough"
]
NEGATIVE_WORDS = [
    "drop", "fall", "plunge", "miss", "weak", "bearish", "downgrade",
    "sell", "loss", "decline", "lawsuit", "investigation", "recall",
    "bankruptcy", "layoff", "cut", "warning", "risk", "concern"
]

# ── VOLUME DETECTION ──────────────────────────────────────────────────────────
def check_volume_spike(ticker):
    try:
        stock = yf.Ticker(ticker)
        hist  = stock.history(period="25d", interval="1d")
        if len(hist) < 5:
            return None

        avg_volume   = hist["Volume"].iloc[:-1].mean()
        today_volume = hist["Volume"].iloc[-1]
        today_close  = hist["Close"].iloc[-1]
        prev_close   = hist["Close"].iloc[-2]
        price_change = ((today_close - prev_close) / prev_close) * 100
        ratio        = today_volume / avg_volume if avg_volume > 0 else 0

        if ratio >= VOLUME_THRESHOLD:
            return {
                "ticker":       ticker,
                "today_volume": int(today_volume),
                "avg_volume":   int(avg_volume),
                "ratio":        round(ratio, 2),
                "price":        round(today_close, 2),
                "change_pct":   round(price_change, 2),
            }
    except Exception as e:
        print(f"  ✗ Error fetching {ticker}: {e}")
    return None

# ── NEWS FETCHING ─────────────────────────────────────────────────────────────
def fetch_news(ticker):
    if not NEWS_API_KEY:
        return []
    try:
        # Get company name for better search results
        stock = yf.Ticker(ticker)
        info  = stock.info
        company = info.get("shortName", ticker)

        from_date = (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d")
        url = (
            f"https://newsapi.org/v2/everything"
            f"?q={company}+stock"
            f"&from={from_date}"
            f"&sortBy=publishedAt"
            f"&language=en"
            f"&pageSize=10"
            f"&apiKey={NEWS_API_KEY}"
        )
        res  = requests.get(url, timeout=10)
        data = res.json()
        return data.get("articles", [])
    except Exception as e:
        print(f"  ✗ News fetch error for {ticker}: {e}")
        return []

# ── SENTIMENT ANALYSIS ────────────────────────────────────────────────────────
def analyze_sentiment(articles):
    if not articles:
        return {"score": 0, "label": "neutral", "positive": 0, "negative": 0, "total": 0, "headlines": []}

    positive_count = 0
    negative_count = 0
    headlines = []

    for article in articles[:10]:
        title = (article.get("title") or "").lower()
        desc  = (article.get("description") or "").lower()
        text  = title + " " + desc

        pos = sum(1 for w in POSITIVE_WORDS if w in text)
        neg = sum(1 for w in NEGATIVE_WORDS if w in text)

        positive_count += pos
        negative_count += neg

        if article.get("title"):
            headlines.append({
                "title":  article["title"],
                "url":    article.get("url", ""),
                "source": article.get("source", {}).get("name", ""),
                "bias":   "positive" if pos > neg else ("negative" if neg > pos else "neutral")
            })

    total = positive_count + negative_count
    if total == 0:
        score = 0
        label = "neutral"
    else:
        score = round((positive_count - negative_count) / total * 100, 1)
        if score >= 20:
            label = "positive"
        elif score <= -20:
            label = "negative"
        else:
            label = "neutral"

    return {
        "score":     score,
        "label":     label,
        "positive":  positive_count,
        "negative":  negative_count,
        "total":     total,
        "headlines": headlines[:5]
    }

# ── VERDICT ───────────────────────────────────────────────────────────────────
def get_verdict(volume_data, sentiment):
    ratio  = volume_data["ratio"]
    change = volume_data["change_pct"]
    label  = sentiment["label"]

    # High volume + positive news + price up = likely real buying
    if ratio >= 3 and label == "positive" and change > 0:
        return "🟢 Likely real buying — volume spike backed by positive news"
    # High volume + negative news + price down = likely real selling
    if ratio >= 3 and label == "negative" and change < 0:
        return "🔴 Likely real selling — volume spike backed by negative news"
    # High volume + neutral/no news = possibly noise or insider activity
    if label == "neutral":
        return "🟡 Possibly noise — high volume but no clear news catalyst"
    # Conflicting signals
    if label == "positive" and change < 0:
        return "🟡 Mixed signals — positive news but price declining"
    if label == "negative" and change > 0:
        return "🟡 Mixed signals — negative news but price rising"

    return "🟡 Unclear — monitor further"

# ── EMAIL ─────────────────────────────────────────────────────────────────────
def build_email(alerts):
    cards = ""
    for a in alerts:
        v = a["volume"]
        s = a["sentiment"]
        verdict = a["verdict"]

        price_color = "#2ecc71" if v["change_pct"] >= 0 else "#e74c3c"
        arrow = "▲" if v["change_pct"] >= 0 else "▼"

        sent_color = {"positive": "#2ecc71", "negative": "#e74c3c", "neutral": "#f39c12"}[s["label"]]

        headlines_html = ""
        for h in s["headlines"]:
            h_color = {"positive": "#2ecc71", "negative": "#e74c3c", "neutral": "#888"}[h["bias"]]
            headlines_html += f"""
            <div style="padding:6px 0;border-bottom:1px solid #f0f0f0;font-size:12px">
              <span style="color:{h_color};margin-right:6px">{'▲' if h['bias']=='positive' else ('▼' if h['bias']=='negative' else '·')}</span>
              <a href="{h['url']}" style="color:#333;text-decoration:none">{h['title'][:80]}{'...' if len(h['title'])>80 else ''}</a>
              <span style="color:#bbb;font-size:11px;margin-left:6px">{h['source']}</span>
            </div>"""

        if not headlines_html:
            headlines_html = '<div style="color:#bbb;font-size:12px;padding:8px 0">No recent news found.</div>'

        cards += f"""
        <div style="background:#fff;border:1px solid #e0e0e0;padding:20px;margin-bottom:16px">
          <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:12px">
            <span style="font-size:20px;font-weight:700">{v['ticker']}</span>
            <span style="color:{price_color};font-size:14px">{arrow} {abs(v['change_pct'])}% · ${v['price']}</span>
          </div>

          <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin-bottom:14px;font-size:12px">
            <div>
              <div style="color:#aaa;text-transform:uppercase;font-size:10px;margin-bottom:2px">Volume</div>
              <div style="font-weight:600">{v['today_volume']:,}</div>
            </div>
            <div>
              <div style="color:#aaa;text-transform:uppercase;font-size:10px;margin-bottom:2px">vs 20d avg</div>
              <div style="font-weight:600;color:#e67e22">{v['ratio']}x</div>
            </div>
            <div>
              <div style="color:#aaa;text-transform:uppercase;font-size:10px;margin-bottom:2px">Sentiment</div>
              <div style="font-weight:600;color:{sent_color}">{s['label'].upper()} ({s['score']:+.0f})</div>
            </div>
          </div>

          <div style="background:#f7f6f3;padding:10px 12px;margin-bottom:14px;font-size:13px;border-left:3px solid #333">
            {verdict}
          </div>

          <div style="font-size:11px;color:#aaa;text-transform:uppercase;margin-bottom:6px">Recent Headlines</div>
          {headlines_html}
        </div>"""

    return f"""
    <html><body style="font-family:monospace;background:#f7f6f3;padding:32px">
    <div style="max-width:600px;margin:0 auto">
      <h2 style="margin:0 0 4px;font-size:15px">⚡ Volume + Sentiment Alert</h2>
      <p style="margin:0 0 20px;color:#888;font-size:12px">
        {len(alerts)} stock{"s" if len(alerts)>1 else ""} detected · {datetime.now().strftime("%Y-%m-%d %H:%M")}
      </p>
      {cards}
      <p style="font-size:11px;color:#bbb;margin-top:8px">
        Data: Yahoo Finance (15min delay) + NewsAPI · Not financial advice.
      </p>
    </div>
    </body></html>"""

def send_email(subject, body):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = EMAIL_SENDER
    msg["To"]      = EMAIL_RECEIVER
    msg.attach(MIMEText(body, "html"))
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_SENDER, EMAIL_PASSWORD)
            server.sendmail(EMAIL_SENDER, EMAIL_RECEIVER, msg.as_string())
        print(f"  ✓ Email sent: {subject}")
    except Exception as e:
        print(f"  ✗ Email failed: {e}")

# ── MAIN LOOP ─────────────────────────────────────────────────────────────────
def main():
    print("Volume + Sentiment Monitor started")
    print(f"  Watchlist  : {', '.join(WATCHLIST)}")
    print(f"  Threshold  : {VOLUME_THRESHOLD}x average volume")
    print(f"  Interval   : {CHECK_INTERVAL}s ({CHECK_INTERVAL//60} min)")
    print(f"  News API   : {'enabled' if NEWS_API_KEY else 'disabled (set NEWS_API_KEY)'}")
    print()

    while True:
        print(f"[scan] {datetime.now().strftime('%H:%M:%S')} — checking {len(WATCHLIST)} stocks…")
        alerts = []

        for ticker in WATCHLIST:
            volume_data = check_volume_spike(ticker)
            if not volume_data:
                print(f"  · {ticker}: normal volume")
                continue

            print(f"  ⚡ {ticker}: {volume_data['ratio']}x volume — fetching news…")
            articles  = fetch_news(ticker)
            sentiment = analyze_sentiment(articles)
            verdict   = get_verdict(volume_data, sentiment)

            print(f"     sentiment: {sentiment['label']} ({sentiment['score']:+.0f}) · {verdict[:40]}…")
            alerts.append({"volume": volume_data, "sentiment": sentiment, "verdict": verdict})

        if alerts:
            subject = f"⚡ {', '.join(a['volume']['ticker'] for a in alerts)} — Volume + Sentiment Alert"
            send_email(subject, build_email(alerts))
        else:
            print("  No spikes detected.")

        print(f"  Next check in {CHECK_INTERVAL//60} min.\n")
        time.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    main()
