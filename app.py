import os
from datetime import datetime, timezone
from flask import Flask, jsonify, render_template, request
from models import Habit, User, db

STARTER_PRESETS = {
    "word": {
        "title": "Сдержать слово себе до вечера",
        "xp_bonus": 25,
        "punchline": "Слово себе — это фундамент. Без него любые планы пустой звук.",
    },
    "focus": {
        "title": "45 минут жёсткого фокуса без отвлечений",
        "xp_bonus": 25,
        "punchline": "Кто управляет вниманием — тот управляет днём. Остальное — шум.",
    },
}


def create_app():
    app = Flask(__name__, template_folder="html_pages")
    basedir = os.path.abspath(os.path.dirname(__file__))
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(basedir, "habits.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    with app.app_context():
        db.create_all()

    def get_or_create_user(tg_id: str) -> User:
        clean_id = (tg_id or "guest_demo").strip()[:64]
        user = User.query.filter_by(telegram_id=clean_id).first()
        if not user:
            user = User(telegram_id=clean_id, xp=0, streak=1)
            db.session.add(user)
            db.session.commit()
        else:
            user.last_active_at = datetime.now(timezone.utc)
            db.session.commit()
        return user

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.get("/api/state")
    def get_state():
        tg_id = request.args.get("telegram_id", "guest_demo")
        user = get_or_create_user(tg_id)
        habits = [{"id": h.id, "title": h.title, "done_today": h.done_today} for h in user.habits]
        return jsonify({
            "telegram_id": user.telegram_id,
            "start_choice": user.start_choice,
            "xp": user.xp,
            "streak": user.streak,
            "active": True,
            "habits": habits,
        })

    @app.post("/api/start")
    def start_path():
        data = request.get_json(silent=True) or {}
        tg_id = str(data.get("telegram_id", "guest_demo"))
        choice = data.get("choice")

        if choice not in STARTER_PRESETS:
            return jsonify({"error": "Выберите один из двух вариантов"}), 400

        user = get_or_create_user(tg_id)
        preset = STARTER_PRESETS[choice]
        user.start_choice = choice
        user.xp += preset["xp_bonus"]
        if user.streak < 1:
            user.streak = 1

        if not user.habits:
            db.session.add(Habit(user_id=user.id, title=preset["title"], done_today=False))

        db.session.commit()

        return jsonify({
            "ok": True,
            "telegram_id": user.telegram_id,
            "start_choice": user.start_choice,
            "punchline": preset["punchline"],
            "xp": user.xp,
            "streak": user.streak,
            "habits": [{"id": h.id, "title": h.title, "done_today": h.done_today} for h in user.habits],
        })

    @app.post("/api/habits/<int:habit_id>/toggle")
    def toggle_habit(habit_id: int):
        data = request.get_json(silent=True) or {}
        tg_id = str(data.get("telegram_id", "guest_demo"))
        user = get_or_create_user(tg_id)
        habit = Habit.query.filter_by(id=habit_id, user_id=user.id).first_or_404()

        habit.done_today = not habit.done_today
        if habit.done_today:
            user.xp += 50
        else:
            user.xp = max(0, user.xp - 50)

        db.session.commit()

        return jsonify({
            "ok": True,
            "xp": user.xp,
            "streak": user.streak,
            "habit": {"id": habit.id, "title": habit.title, "done_today": habit.done_today},
        })

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)