# Volume + Sentiment Alert

Monitors US stocks for unusual volume spikes, then automatically fetches recent news and analyzes sentiment to help you determine whether the spike is driven by real news — or just noise.

## How it works

Every 30 minutes, the script:
1. Checks each stock's volume against its 20-day average
2. If a spike is detected, fetches recent news headlines via NewsAPI
3. Analyzes headline sentiment (positive / negative / neutral)
4. Combines volume data + sentiment to produce a verdict:
   - 🟢 **Likely real buying** — volume spike backed by positive news
   - 🔴 **Likely real selling** — volume spike backed by negative news
   - 🟡 **Possibly noise** — high volume but no clear news catalyst
5. Sends a formatted email alert with headlines and analysis

## Setup

**1. Clone the repo**

```bash
git clone https://github.com/xhqi01/volume-sentiment-alert.git
cd volume-sentiment-alert
pip install -r requirements.txt
```

**2. Create your `.env` file**

```bash
cp .env.example .env
```

Edit `.env`:

```
EMAIL_SENDER=you@gmail.com
EMAIL_PASSWORD=xxxx xxxx xxxx xxxx
EMAIL_RECEIVER=you@gmail.com
NEWS_API_KEY=your_newsapi_key_here
WATCHLIST=AAPL,MSFT,NVDA,TSLA
VOLUME_THRESHOLD=3.0
CHECK_INTERVAL=1800
```

- **Gmail App Password**: generate at [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
- **NewsAPI key**: get a free key at [newsapi.org](https://newsapi.org) (100 requests/day free)
- `NEWS_API_KEY` is optional — if omitted, volume spikes are still detected but without sentiment analysis

**3. Run locally**

```bash
python monitor.py
```

## Deploy to Render (runs 24/7 for free)

1. Push this repo to GitHub
2. Go to [render.com](https://render.com) → New → **Background Worker**
3. Connect your GitHub repo
4. Set **Build Command**: `pip install -r requirements.txt`
5. Set **Start Command**: `python monitor.py`
6. Under **Environment**, add all variables from your `.env`
7. Click Deploy

## Configuration

| Variable | Default | Description |
|---|---|---|
| `EMAIL_SENDER` | — | Your Gmail address |
| `EMAIL_PASSWORD` | — | Gmail App Password |
| `EMAIL_RECEIVER` | — | Alert destination email |
| `NEWS_API_KEY` | — | NewsAPI key (optional) |
| `WATCHLIST` | `AAPL,MSFT,...` | Comma-separated tickers |
| `VOLUME_THRESHOLD` | `3.0` | Spike threshold (x of 20d avg) |
| `CHECK_INTERVAL` | `1800` | Scan interval in seconds |

## Notes

- Stock data from Yahoo Finance (15-minute delay)
- Sentiment is keyword-based — not ML, intentionally lightweight
- Not financial advice

---

# Volume + Sentiment Alert（日本語）

米国株の出来高急増を検知し、関連ニュースの感情分析と組み合わせて「本物の買い/売りなのか、ノイズなのか」を判定してメールで通知するツールです。

## 仕組み

30分ごとに以下を実行します：
1. 各銘柄の出来高を20日平均と比較
2. 急増を検知した場合、NewsAPI で最新ニュースを取得
3. ヘッドラインの感情（ポジティブ/ネガティブ/ニュートラル）を分析
4. 出来高＋感情を組み合わせて判定：
   - 🟢 **本物の買い** — 出来高急増＋ポジティブなニュース
   - 🔴 **本物の売り** — 出来高急増＋ネガティブなニュース
   - 🟡 **ノイズの可能性** — 急増しているがニュースの裏付けなし
5. ヘッドラインと分析結果をメールで送信

## セットアップ

**1. クローン**

```bash
git clone https://github.com/xhqi01/volume-sentiment-alert.git
cd volume-sentiment-alert
pip install -r requirements.txt
```

**2. `.env` ファイルを作成**

```bash
cp .env.example .env
```

`.env` を編集：

```
EMAIL_SENDER=you@gmail.com
EMAIL_PASSWORD=xxxx xxxx xxxx xxxx
EMAIL_RECEIVER=you@gmail.com
NEWS_API_KEY=your_newsapi_key_here
WATCHLIST=AAPL,MSFT,NVDA,TSLA
VOLUME_THRESHOLD=3.0
CHECK_INTERVAL=1800
```

- **GmailアプリパスワードI**: [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords) で生成
- **NewsAPI key**: [newsapi.org](https://newsapi.org) で無料取得（1日100リクエスト）
- `NEWS_API_KEY` は任意。未設定でも出来高検知は動作します

**3. ローカルで実行**

```bash
python monitor.py
```

## Renderへのデプロイ（24時間稼働・無料）

1. このリポジトリをGitHubにプッシュ
2. [render.com](https://render.com) → New → **Background Worker**
3. GitHubリポジトリを接続
4. **Build Command**: `pip install -r requirements.txt`
5. **Start Command**: `python monitor.py`
6. **Environment** に `.env` の変数をすべて追加
7. Deploy をクリック

## 注意事項

- 株価データはYahoo Finance（15分遅延）
- 感情分析はキーワードベース（MLではなく軽量実装）
- 投資アドバイスではありません
