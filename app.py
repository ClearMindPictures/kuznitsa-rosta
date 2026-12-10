import os
import sqlite3
from flask import Flask, jsonify, render_template, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "habits.db")

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS habits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT DEFAULT 'general',
                done INTEGER DEFAULT 0
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS user_choices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                choice TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


init_db()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/start", methods=["POST"])
def api_start():
    data = request.get_json(silent=True) or {}
    choice = data.get("choice") or data.get("vector") or ""
    user_id = str(data.get("user_id") or "")

    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO user_choices (user_id, choice) VALUES (?, ?)",
            (user_id, choice),
        )
        conn.commit()
        choice_id = cur.lastrowid

    return jsonify({"status": "ok", "id": choice_id, "choice": choice}), 200


@app.route("/api/habits", methods=["GET", "POST"])
def habits():
    if request.method == "GET":
        with get_db() as conn:
            rows = conn.execute(
                "SELECT id, title, category, done FROM habits ORDER BY id DESC"
            ).fetchall()
        return jsonify([dict(r) for r in rows])

    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    category = (data.get("category") or "general").strip()
    if not title:
        return jsonify({"error": "title is required"}), 400

    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO habits (title, category, done) VALUES (?, ?, 0)",
            (title, category),
        )
        conn.commit()
        habit_id = cur.lastrowid

    return jsonify({"id": habit_id, "title": title, "category": category, "done": 0}), 201


@app.route("/api/habits/<int:habit_id>/toggle", methods=["POST"])
def toggle_habit(habit_id):
    with get_db() as conn:
        row = conn.execute(
            "SELECT done FROM habits WHERE id = ?", (habit_id,)
        ).fetchone()
        if not row:
            return jsonify({"error": "not found"}), 404
        new_done = 0 if row["done"] else 1
        conn.execute(
            "UPDATE habits SET done = ? WHERE id = ?", (new_done, habit_id)
        )
        conn.commit()

    return jsonify({"id": habit_id, "done": new_done})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)