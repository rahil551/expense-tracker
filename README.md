# Expense Tracker — Telegram + Dashboard

Track expenses via Telegram and view them on a web dashboard.

---

## Project structure

```
expense-tracker/
├── bot/
│   └── bot.py          ← Telegram bot (Python)
├── server/
│   ├── server.js       ← REST API (Node.js + SQLite)
│   └── package.json
└── dashboard/
    └── index.html      ← Web dashboard (open in browser)
```

---

## Step 1 — Create your Telegram Bot

1. Open Telegram and message **@BotFather**
2. Send `/newbot` and follow the prompts
3. Copy the **token** you receive (looks like `123456:ABCdef...`)

---

## Step 2 — Start the API server

```bash
cd server
npm install
node server.js
```

The API runs on **http://localhost:3000**

---

## Step 3 — Start the Telegram bot

```bash
cd bot
pip install python-telegram-bot requests
BOT_TOKEN=your_token_here API_URL=http://localhost:3000 python bot.py
```

---

## Step 4 — Open the dashboard

Open `dashboard/index.html` in your browser.  
The dashboard auto-refreshes every 30 seconds, so expenses you add via Telegram appear automatically.

---

## How to use the Telegram bot

| Message | What it does |
|---------|--------------|
| `/add 450 Lunch` | Adds ₹450, guesses category (Food) |
| `/add 1200 Groceries Food` | Adds ₹1200 under Food |
| `spent 200 on auto` | Natural language — adds ₹200 Transport |
| `200 groceries` | Short form works too |
| `/summary` | Shows total + by-category breakdown |
| `/list` | Last 5 expenses |
| `/delete 12` | Deletes expense with ID 12 |

---

## Deploy to a server (optional)

To run 24/7 so the bot works from your phone anywhere:

1. **Rent a VPS** — DigitalOcean, Hetzner, or Railway.app (free tier)
2. Upload the `server/` folder and run `node server.js` with **pm2** or systemd
3. Upload the `bot/` folder and run with **pm2** or screen
4. Update `API` in `dashboard/index.html` to your server's public URL
5. Host `dashboard/index.html` on Netlify (free) or open it locally

### Quick deploy with Railway (easiest)

1. Push this repo to GitHub
2. Go to railway.app → New Project → Deploy from GitHub
3. Set environment variable `BOT_TOKEN` in Railway dashboard
4. Done — Railway runs both the server and bot

---

## API reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/expenses` | Add expense `{title, amount, category}` |
| GET | `/expenses` | List expenses (`?limit=50&category=Food`) |
| GET | `/expenses/summary` | Totals + by-category |
| GET | `/expenses/daily` | Last 30 days daily totals |
| DELETE | `/expenses/:id` | Delete by ID |
