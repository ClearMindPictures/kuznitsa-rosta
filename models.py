from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    telegram_id = db.Column(db.String(64), unique=True, nullable=False)
    start_choice = db.Column(db.String(64), nullable=True)
    xp = db.Column(db.Integer, default=0)
    streak = db.Column(db.Integer, default=0)
    last_active_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    habits = db.relationship("Habit", backref="user", lazy=True, cascade="all, delete-orphan")


class Habit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    title = db.Column(db.String(120), nullable=False)
    done_today = db.Column(db.Boolean, default=False)