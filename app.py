import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "replace-with-a-secure-secret-key"

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "expenses.db")

CATEGORIES = ["Food", "Travel", "Shopping", "Entertainment", "Utilities", "Other"]


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE_PATH, detect_types=sqlite3.PARSE_DECLTYPES)
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@app.teardown_appcontext
def teardown_db(exception):
    close_db(exception)


def init_db():
    db = get_db()
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL
        )
        """
    )
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            expense_date DATE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
        """
    )
    db.commit()


_db_initialized = False

@app.before_request
def setup():
    global _db_initialized
    if not _db_initialized:
        init_db()
        _db_initialized = True


def get_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return user


@app.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        if not name or not email or not password:
            flash("Please fill out every field.", "danger")
            return redirect(url_for("register"))

        db = get_db()
        existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            flash("Email already registered. Please log in.", "warning")
            return redirect(url_for("login"))

        password_hash = generate_password_hash(password)
        db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, password_hash),
        )
        db.commit()
        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            flash(f"Welcome back, {user['name']}!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    user = get_user()
    if not user:
        return redirect(url_for("login"))

    db = get_db()
    if request.method == "POST":
        title = request.form["title"].strip()
        category = request.form["category"]
        amount = request.form["amount"]
        expense_date = request.form["expense_date"]
        if not title or not category or not amount or not expense_date:
            flash("All fields are required to add an expense.", "danger")
            return redirect(url_for("dashboard"))
        try:
            amount_value = float(amount)
            date_value = datetime.strptime(expense_date, "%Y-%m-%d").date()
        except ValueError:
            flash("Enter a valid amount and date.", "danger")
            return redirect(url_for("dashboard"))
        db.execute(
            "INSERT INTO expenses (user_id, title, category, amount, expense_date) VALUES (?, ?, ?, ?, ?)",
            (user["id"], title, category, amount_value, date_value),
        )
        db.commit()
        flash("Expense added successfully.", "success")
        return redirect(url_for("dashboard"))

    today = datetime.now().strftime("%Y-%m-%d")
    expenses = db.execute(
        "SELECT * FROM expenses WHERE user_id = ? ORDER BY expense_date DESC LIMIT 12",
        (user["id"],),
    ).fetchall()

    current_month = datetime.now().strftime("%Y-%m")
    monthly_total = db.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total FROM expenses WHERE user_id = ? AND strftime('%Y-%m', expense_date) = ?",
        (user["id"], current_month),
    ).fetchone()["total"]

    category_breakdown = db.execute(
        "SELECT category, COALESCE(SUM(amount), 0) AS total FROM expenses WHERE user_id = ? AND strftime('%Y-%m', expense_date) = ? GROUP BY category",
        (user["id"], current_month),
    ).fetchall()

    monthly_history = db.execute(
        "SELECT strftime('%Y-%m', expense_date) AS month, COALESCE(SUM(amount), 0) AS total FROM expenses WHERE user_id = ? GROUP BY month ORDER BY month DESC LIMIT 6",
        (user["id"],),
    ).fetchall()

    monthly_history = list(reversed(monthly_history))
    months = [row["month"] for row in monthly_history]
    month_totals = [round(row["total"], 2) for row in monthly_history]
    prediction_value = 0
    if month_totals:
        prediction_value = round(sum(month_totals[-3:]) / min(len(month_totals), 3), 2)

    return render_template(
        "dashboard.html",
        user=user,
        categories=CATEGORIES,
        today=today,
        expenses=expenses,
        monthly_total=round(monthly_total, 2),
        category_breakdown=category_breakdown,
        months=months,
        month_totals=month_totals,
        prediction_value=prediction_value,
    )


if __name__ == "__main__":
    app.run(debug=True)
