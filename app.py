from flask import Flask, render_template, request, jsonify
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")


# ---------- DB SETUP ----------
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS people (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            amount REAL NOT NULL,
            paid_by INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (paid_by) REFERENCES people (id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS expense_splits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            expense_id INTEGER NOT NULL,
            person_id INTEGER NOT NULL,
            share REAL NOT NULL,
            FOREIGN KEY (expense_id) REFERENCES expenses (id),
            FOREIGN KEY (person_id) REFERENCES people (id)
        )
    """)
    conn.commit()
    conn.close()


# ---------- ROUTES: PAGES ----------
@app.route("/")
def index():
    return render_template("index.html")


# ---------- ROUTES: PEOPLE ----------
@app.route("/api/people", methods=["GET"])
def get_people():
    conn = get_db()
    people = conn.execute("SELECT * FROM people ORDER BY name").fetchall()
    conn.close()
    return jsonify([dict(p) for p in people])


@app.route("/api/people", methods=["POST"])
def add_person():
    data = request.get_json()
    name = data.get("name", "").strip()
    if not name:
        return jsonify({"error": "Name is required"}), 400

    conn = get_db()
    try:
        conn.execute("INSERT INTO people (name) VALUES (?)", (name,))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": "Person already exists"}), 400
    conn.close()
    return jsonify({"message": "Person added"}), 201


@app.route("/api/people/<int:person_id>", methods=["DELETE"])
def delete_person(person_id):
    conn = get_db()
    conn.execute("DELETE FROM people WHERE id = ?", (person_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Person deleted"})


# ---------- ROUTES: EXPENSES ----------
@app.route("/api/expenses", methods=["GET"])
def get_expenses():
    conn = get_db()
    expenses = conn.execute("""
        SELECT e.id, e.description, e.amount, e.created_at,
               p.name AS paid_by_name, p.id AS paid_by_id
        FROM expenses e
        JOIN people p ON e.paid_by = p.id
        ORDER BY e.created_at DESC
    """).fetchall()

    result = []
    for e in expenses:
        splits = conn.execute("""
            SELECT es.share, p.name
            FROM expense_splits es
            JOIN people p ON es.person_id = p.id
            WHERE es.expense_id = ?
        """, (e["id"],)).fetchall()
        result.append({
            "id": e["id"],
            "description": e["description"],
            "amount": e["amount"],
            "paid_by": e["paid_by_name"],
            "paid_by_id": e["paid_by_id"],
            "created_at": e["created_at"],
            "splits": [{"name": s["name"], "share": s["share"]} for s in splits]
        })
    conn.close()
    return jsonify(result)


@app.route("/api/expenses", methods=["POST"])
def add_expense():
    data = request.get_json()
    description = data.get("description", "").strip()
    amount = data.get("amount")
    paid_by = data.get("paid_by")
    split_among = data.get("split_among", [])  # list of person ids

    if not description or not amount or not paid_by or not split_among:
        return jsonify({"error": "Missing required fields"}), 400

    try:
        amount = float(amount)
    except ValueError:
        return jsonify({"error": "Invalid amount"}), 400

    share = round(amount / len(split_among), 2)

    conn = get_db()
    cur = conn.execute(
        "INSERT INTO expenses (description, amount, paid_by, created_at) VALUES (?, ?, ?, ?)",
        (description, amount, paid_by, datetime.now().isoformat())
    )
    expense_id = cur.lastrowid

    for person_id in split_among:
        conn.execute(
            "INSERT INTO expense_splits (expense_id, person_id, share) VALUES (?, ?, ?)",
            (expense_id, person_id, share)
        )

    conn.commit()
    conn.close()
    return jsonify({"message": "Expense added"}), 201


@app.route("/api/expenses/<int:expense_id>", methods=["DELETE"])
def delete_expense(expense_id):
    conn = get_db()
    conn.execute("DELETE FROM expense_splits WHERE expense_id = ?", (expense_id,))
    conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Expense deleted"})


# ---------- ROUTES: BALANCES & SETTLE UP ----------
@app.route("/api/balances", methods=["GET"])
def get_balances():
    conn = get_db()
    people = conn.execute("SELECT * FROM people").fetchall()
    balances = {p["id"]: {"name": p["name"], "balance": 0.0} for p in people}

    expenses = conn.execute("SELECT * FROM expenses").fetchall()
    for e in expenses:
        # Payer gets credited the full amount
        if e["paid_by"] in balances:
            balances[e["paid_by"]]["balance"] += e["amount"]

        splits = conn.execute(
            "SELECT * FROM expense_splits WHERE expense_id = ?", (e["id"],)
        ).fetchall()
        for s in splits:
            if s["person_id"] in balances:
                balances[s["person_id"]]["balance"] -= s["share"]

    conn.close()
    return jsonify([
        {"id": pid, "name": b["name"], "balance": round(b["balance"], 2)}
        for pid, b in balances.items()
    ])


@app.route("/api/settle", methods=["GET"])
def settle_up():
    """
    Minimizes number of transactions needed to settle all debts.
    Greedy algorithm: match the largest creditor with the largest debtor repeatedly.
    """
    balances_response = get_balances()
    balances = balances_response.get_json()

    creditors = [b for b in balances if b["balance"] > 0.01]
    debtors = [b for b in balances if b["balance"] < -0.01]

    creditors.sort(key=lambda x: x["balance"], reverse=True)
    debtors.sort(key=lambda x: x["balance"])

    transactions = []
    i, j = 0, 0
    creditors = [dict(c) for c in creditors]
    debtors = [dict(d) for d in debtors]

    while i < len(debtors) and j < len(creditors):
        debtor = debtors[i]
        creditor = creditors[j]

        amount = min(-debtor["balance"], creditor["balance"])
        amount = round(amount, 2)

        if amount > 0.01:
            transactions.append({
                "from": debtor["name"],
                "to": creditor["name"],
                "amount": amount
            })

        debtor["balance"] += amount
        creditor["balance"] -= amount

        if abs(debtor["balance"]) < 0.01:
            i += 1
        if abs(creditor["balance"]) < 0.01:
            j += 1

    return jsonify(transactions)


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
