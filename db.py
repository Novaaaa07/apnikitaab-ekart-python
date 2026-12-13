import os
import re
import sqlite3
from werkzeug.security import generate_password_hash
from seed_catalog import CATALOG_BOOKS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "apnikitaab.db")
EBOOKS_DIR = os.path.join(BASE_DIR, "ebooks")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def slugify_filename(title, ext=".html"):
    slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")
    return f"{slug[:40] or 'ebook'}{ext}"


def create_sample_ebook(file_name, title, author, category, description):
    os.makedirs(EBOOKS_DIR, exist_ok=True)
    file_path = os.path.join(EBOOKS_DIR, file_name)
    if os.path.exists(file_path):
        return

    content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>{title} — ApniKitaab Edition</title>
  <style>
    body {{ font-family: Georgia, serif; max-width: 720px; margin: 40px auto; padding: 0 20px; line-height: 1.75; color: #2f2f2f; background: #faf9f5; }}
    .cover {{ background: #2f2f2f; color: #f3f2ec; padding: 32px; border-radius: 6px; margin-bottom: 28px; border-left: 8px solid #C5A992; }}
    .badge {{ display: inline-block; background: #C5A992; color: #1f1f1f; padding: 4px 10px; font-size: 11px; font-family: sans-serif; font-weight: bold; text-transform: uppercase; }}
  </style>
</head>
<body>
  <div class="cover">
    <span class="badge">{category}</span>
    <h1>{title}</h1>
    <p>By {author} &bull; ApniKitaab Digital Library</p>
  </div>
  <h2>Overview</h2>
  <p>{description}</p>
  <h2>Chapter 1: Foundations &amp; Core Concepts</h2>
  <p>Welcome to your unlocked copy of <strong>{title}</strong> on ApniKitaab. Strong mastery starts with understanding core principles clearly before practicing advanced problems.</p>
  <h2>Chapter 2: Practical Revision Guide</h2>
  <ul>
    <li>Break each syllabus unit or chapter into concise summary notes.</li>
    <li>Practice previous questions and real-world examples daily.</li>
    <li>Review highlighted formulas, definitions, and key concepts weekly.</li>
  </ul>
</body>
</html>
"""
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)


def init_db():
    os.makedirs(EBOOKS_DIR, exist_ok=True)
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE,
            password_hash TEXT NOT NULL,
            phone TEXT DEFAULT '',
            state TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Non-destructive column & nullability migrations for existing users tables
    user_cols = cur.execute("PRAGMA table_info(users)").fetchall()
    col_names = [r[1] for r in user_cols]
    if "phone" not in col_names:
        cur.execute("ALTER TABLE users ADD COLUMN phone TEXT DEFAULT ''")
    if "state" not in col_names:
        cur.execute("ALTER TABLE users ADD COLUMN state TEXT DEFAULT ''")

    email_col = next((r for r in user_cols if r[1] == "email"), None)
    if email_col and email_col[3] == 1:  # email had NOT NULL; allow mobile-only signups
        cur.execute("PRAGMA foreign_keys = OFF")
        cur.execute("""
            CREATE TABLE users_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE,
                password_hash TEXT NOT NULL,
                phone TEXT DEFAULT '',
                state TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cur.execute("""
            INSERT INTO users_new (id, name, email, password_hash, phone, state, created_at)
            SELECT id, name, NULLIF(email, ''), password_hash, COALESCE(phone, ''), COALESCE(state, ''), created_at
            FROM users
        """)
        cur.execute("DROP TABLE users")
        cur.execute("ALTER TABLE users_new RENAME TO users")
        cur.execute("PRAGMA foreign_keys = ON")

    cur.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_users_phone
        ON users(phone)
        WHERE phone IS NOT NULL AND phone != ''
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            category TEXT NOT NULL,
            price INTEGER NOT NULL,
            description TEXT NOT NULL,
            cover_color TEXT NOT NULL,
            cover_url TEXT DEFAULT '',
            free_url TEXT DEFAULT '',
            file_name TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            book_id INTEGER NOT NULL,
            invoice_no TEXT NOT NULL,
            billing_name TEXT NOT NULL,
            billing_email TEXT NOT NULL,
            billing_phone TEXT NOT NULL,
            billing_state TEXT NOT NULL,
            subtotal REAL NOT NULL,
            discount REAL NOT NULL,
            gst REAL NOT NULL,
            amount REAL NOT NULL,
            utr_number TEXT NOT NULL,
            payment_method TEXT DEFAULT 'UPI',
            payment_status TEXT DEFAULT 'PAID',
            purchased_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (book_id) REFERENCES books (id)
        )
    """)

    # Ensure one demo reader exists for examiners/testing without affecting registered users
    cur.execute(
        "INSERT OR IGNORE INTO users (name, email, password_hash, phone, state) VALUES (?, ?, ?, ?, ?)",
        ("Demo Reader", "reader@apnikitaab.in", generate_password_hash("reader123"), "9876543210", "Uttar Pradesh"),
    )

    cur.execute("SELECT COUNT(*) FROM books")
    if cur.fetchone()[0] == 0:
        cur.executemany("""
            INSERT INTO books (title, author, category, price, description, cover_color, cover_url, free_url, file_name)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, CATALOG_BOOKS)

    conn.commit()
    conn.close()
