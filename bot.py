"""
Expense Tracker Telegram Bot
-----------------------------
Setup:
  pip install python-telegram-bot requests

Run:
  BOT_TOKEN=your_token API_URL=http://localhost:3000 python bot.py

Commands the bot understands:
  /add 450 Lunch          → adds ₹450 under "Other"
  /add 450 Lunch Food     → adds ₹450 under "Food"
  /summary                → total + top categories
  /list                   → last 5 expenses
  /delete <id>            → delete an expense by ID
  /help                   → show all commands

You can also just send natural messages like:
  "spent 200 on auto"
  "1200 groceries food"
"""

import os
import re
import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
API_URL   = os.environ.get("API_URL", "http://localhost:3000")

CATEGORIES = ["food", "transport", "shopping", "bills", "entertainment", "health", "other"]

def guess_category(text: str) -> str:
    text = text.lower()
    mapping = {
        "food": ["food", "lunch", "dinner", "breakfast", "eat", "restaurant", "swiggy", "zomato", "cafe", "snack", "chai", "coffee"],
        "transport": ["transport", "auto", "uber", "ola", "cab", "bus", "train", "metro", "fuel", "petrol", "diesel", "rickshaw"],
        "shopping": ["shopping", "amazon", "flipkart", "clothes", "shoes", "buy", "purchase", "market"],
        "bills": ["bill", "electricity", "water", "internet", "wifi", "recharge", "mobile", "phone", "rent", "gas"],
        "entertainment": ["movie", "netflix", "prime", "game", "concert", "ticket", "entertainment", "sport"],
        "health": ["medicine", "doctor", "hospital", "pharmacy", "gym", "health", "medical"],
    }
    for cat, keywords in mapping.items():
        if any(k in text for k in keywords):
            return cat.capitalize()
    return "Other"

def parse_expense(text: str):
    """Returns (amount, title, category) or None."""
    text = text.strip()
    # Try: /add <amount> <title> [category]
    m = re.match(r'^/?add\s+(\d+(?:\.\d+)?)\s+(.+)$', text, re.IGNORECASE)
    if m:
        amount = float(m.group(1))
        rest   = m.group(2).strip()
        parts  = rest.rsplit(None, 1)
        if len(parts) == 2 and parts[1].lower() in CATEGORIES:
            title, cat = parts[0], parts[1].capitalize()
        else:
            title, cat = rest, guess_category(rest)
        return amount, title, cat

    # Natural: "200 lunch" or "spent 200 on auto"
    m = re.search(r'(\d+(?:\.\d+)?)\s+(.+)', text, re.IGNORECASE)
    if m:
        amount = float(m.group(1))
        rest   = m.group(2).strip()
        rest   = re.sub(r'^(on|for|at)\s+', '', rest, flags=re.IGNORECASE)
        parts  = rest.rsplit(None, 1)
        if len(parts) == 2 and parts[1].lower() in CATEGORIES:
            title, cat = parts[0], parts[1].capitalize()
        else:
            title, cat = rest, guess_category(rest)
        return amount, title, cat

    return None

async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 *Expense Tracker Bot*\n\n"
        "Track your expenses right from Telegram.\n\n"
        "*Add an expense:*\n"
        "`/add 450 Lunch`\n"
        "`/add 1200 Groceries Food`\n"
        "Or just type: `spent 200 on auto`\n\n"
        "*Other commands:*\n"
        "`/summary` — totals by category\n"
        "`/list` — last 5 expenses\n"
        "`/delete <id>` — remove an entry\n"
        "`/help` — show this message",
        parse_mode="Markdown"
    )

async def cmd_add(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = " ".join(ctx.args) if ctx.args else ""
    parsed = parse_expense("add " + text)
    if not parsed:
        await update.message.reply_text("Usage: `/add <amount> <title> [category]`\nExample: `/add 450 Lunch Food`", parse_mode="Markdown")
        return
    amount, title, cat = parsed
    try:
        r = requests.post(f"{API_URL}/expenses", json={"title": title, "amount": amount, "category": cat}, timeout=5)
        r.raise_for_status()
        exp = r.json()
        await update.message.reply_text(
            f"✅ Added!\n*{title}* — ₹{amount:,.0f} ({cat})\nID: `{exp['id']}`",
            parse_mode="Markdown"
        )
    except Exception as e:
        await update.message.reply_text(f"❌ Could not save: {e}")

async def cmd_summary(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    try:
        r = requests.get(f"{API_URL}/expenses/summary", timeout=5)
        r.raise_for_status()
        data = r.json()
        lines = [f"📊 *Expense Summary*\n", f"Total: ₹{data['total']:,.0f}", f"Transactions: {data['count']}\n", "*By category:*"]
        for cat, amt in sorted(data["by_category"].items(), key=lambda x: -x[1]):
            lines.append(f"  {cat}: ₹{amt:,.0f}")
        await update.message.reply_text("\n".join(lines), parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"❌ Error fetching summary: {e}")

async def cmd_list(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    try:
        r = requests.get(f"{API_URL}/expenses?limit=5", timeout=5)
        r.raise_for_status()
        exps = r.json()
        if not exps:
            await update.message.reply_text("No expenses yet. Use `/add` to add one.", parse_mode="Markdown")
            return
        lines = ["📋 *Last 5 expenses:*\n"]
        for e in exps:
            lines.append(f"`{e['id']}` {e['title']} — ₹{e['amount']:,.0f} ({e['category']})")
        await update.message.reply_text("\n".join(lines), parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}")

async def cmd_delete(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text("Usage: `/delete <id>`", parse_mode="Markdown")
        return
    eid = ctx.args[0]
    try:
        r = requests.delete(f"{API_URL}/expenses/{eid}", timeout=5)
        r.raise_for_status()
        await update.message.reply_text(f"🗑️ Expense `{eid}` deleted.", parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"❌ Could not delete: {e}")

async def handle_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = update.message.text or ""
    parsed = parse_expense(text)
    if parsed:
        amount, title, cat = parsed
        try:
            r = requests.post(f"{API_URL}/expenses", json={"title": title, "amount": amount, "category": cat}, timeout=5)
            r.raise_for_status()
            exp = r.json()
            await update.message.reply_text(
                f"✅ Got it! *{title}* — ₹{amount:,.0f} ({cat})\nID: `{exp['id']}`",
                parse_mode="Markdown"
            )
        except Exception as e:
            await update.message.reply_text(f"❌ Saved failed: {e}")
    else:
        await update.message.reply_text(
            "I didn't understand that.\nTry: `200 lunch` or `/add 450 Groceries Food`",
            parse_mode="Markdown"
        )

def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help",  cmd_start))
    app.add_handler(CommandHandler("add",   cmd_add))
    app.add_handler(CommandHandler("summary", cmd_summary))
    app.add_handler(CommandHandler("list",  cmd_list))
    app.add_handler(CommandHandler("delete", cmd_delete))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
