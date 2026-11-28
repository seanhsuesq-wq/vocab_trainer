import sqlite3

conn = sqlite3.connect(
    "database/progress.db"
)

cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS attempts (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    email TEXT,

    vocab_id INTEGER,

    correct INTEGER,

    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS word_history (

    email TEXT,

    word_id INTEGER,

    word TEXT,

    attempts INTEGER,

    correct INTEGER,

    last_seen DATETIME,

    PRIMARY KEY (
        email,
        word_id
    )
)
""")

conn.commit()

conn.close()

print("Database initialized")