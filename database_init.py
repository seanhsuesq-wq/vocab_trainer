# database_init.py

import sqlite3

conn = sqlite3.connect("database/progress.db")

cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS attempts(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT,
    vocab_id INTEGER,
    correct INTEGER,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
)
""")

conn.commit()
conn.close()

print("Database initialized")