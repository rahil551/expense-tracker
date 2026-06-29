/**
 * Expense Tracker API Server
 * Uses lowdb (pure JS, no compilation needed — works on Windows without Visual Studio)
 *
 * Setup:   npm install
 * Run:     node server.js
 */

const express = require("express");
const cors    = require("cors");
const path    = require("path");
const fs      = require("fs");
const low     = require("lowdb");
const FileSync = require("lowdb/adapters/FileSync");

const app  = express();
const PORT = process.env.PORT || 3000;

// JSON file database — no compilation required
const adapter = new FileSync(path.join(__dirname, "expenses.json"));
const db = low(adapter);

db.defaults({ expenses: [], nextId: 1 }).write();

app.use(cors());
app.use(express.json());

// ── Helper ────────────────────────────────────────────────────────────────────
function now() { return new Date().toISOString(); }

function thisMonthTotal() {
  const m = new Date().toISOString().slice(0, 7); // "2026-06"
  return db.get("expenses")
    .filter(e => e.created_at.startsWith(m))
    .reduce((s, e) => s + e.amount, 0)
    .value();
}

// ── Routes ────────────────────────────────────────────────────────────────────

// POST /expenses
app.post("/expenses", (req, res) => {
  const { title, amount, category = "Other" } = req.body;
  if (!title || typeof title !== "string" || title.trim() === "")
    return res.status(400).json({ error: "title is required" });
  if (typeof amount !== "number" || amount <= 0)
    return res.status(400).json({ error: "amount must be a positive number" });

  const id  = db.get("nextId").value();
  const exp = { id, title: title.trim(), amount, category: category.trim(), created_at: now() };
  db.get("expenses").push(exp).write();
  db.update("nextId", n => n + 1).write();
  res.status(201).json(exp);
});

// GET /expenses
app.get("/expenses", (req, res) => {
  const limit    = Math.min(parseInt(req.query.limit) || 50, 200);
  const category = req.query.category;
  let chain = db.get("expenses");
  if (category) chain = chain.filter({ category });
  const rows = chain.sortBy(e => -new Date(e.created_at)).take(limit).value();
  res.json(rows);
});

// GET /expenses/summary
app.get("/expenses/summary", (req, res) => {
  const all = db.get("expenses").value();
  const total = all.reduce((s, e) => s + e.amount, 0);
  const by_category = {};
  all.forEach(e => { by_category[e.category] = (by_category[e.category] || 0) + e.amount; });
  res.json({ total, count: all.length, month_total: thisMonthTotal(), by_category });
});

// GET /expenses/daily
app.get("/expenses/daily", (req, res) => {
  const cutoff = new Date();
  cutoff.setDate(cutoff.getDate() - 30);
  const all = db.get("expenses").filter(e => new Date(e.created_at) >= cutoff).value();
  const map = {};
  all.forEach(e => {
    const d = e.created_at.slice(0, 10);
    map[d] = { date: d, total: (map[d]?.total || 0) + e.amount, count: (map[d]?.count || 0) + 1 };
  });
  res.json(Object.values(map).sort((a, b) => a.date.localeCompare(b.date)));
});

// DELETE /expenses/:id
app.delete("/expenses/:id", (req, res) => {
  const id  = parseInt(req.params.id);
  const exp = db.get("expenses").find({ id }).value();
  if (!exp) return res.status(404).json({ error: "not found" });
  db.get("expenses").remove({ id }).write();
  res.json({ deleted: id });
});

app.listen(PORT, () => console.log(`Expense API running on http://localhost:${PORT}`));