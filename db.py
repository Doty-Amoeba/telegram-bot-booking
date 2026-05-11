import sqlite3
from datetime import datetime

conn = sqlite3.connect("db.sqlite3")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    name TEXT,
    phone TEXT,
    service TEXT,
    status TEXT DEFAULT 'новая',
    result TEXT,
    closed_at TEXT
)
""")
conn.commit()

def add_order(user_id, name, phone, service):
    cursor.execute(
        "INSERT INTO orders (user_id, name, phone, service) VALUES (?, ?, ?, ?)",
        (user_id, name, phone, service)
    )
    conn.commit()

def get_orders():
    return cursor.execute("SELECT * FROM orders").fetchall()

def close_order(order_id: int, result: str):
    cursor.execute(
        "UPDATE orders SET status = 'закрыта', result = ?, closed_at = ? WHERE id = ?",
        (result, datetime.now().strftime('%Y-%m-%d %H:%M'), order_id)
    )
    conn.commit()

def get_order_by_id(order_id: int):
    cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
    return cursor.fetchone()