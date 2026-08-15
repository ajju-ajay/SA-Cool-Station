import sqlite3
from pathlib import Path

# Always create the database folder relative to this file
BASE_DIR = Path(__file__).resolve().parent
DATABASE_DIR = BASE_DIR / "database"
DATABASE_DIR.mkdir(parents=True, exist_ok=True)

DATABASE = DATABASE_DIR / "service.db"

DATABASE = "database/service.db"


def get_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def init_database():
    connection = get_connection()

    # Bookings table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            service TEXT NOT NULL,
            problem TEXT,
            address TEXT NOT NULL,
            booking_date TEXT NOT NULL,
            booking_time TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Chat messages table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT NOT NULL,
    message TEXT NOT NULL,
    sender TEXT NOT NULL,
    is_read INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
    """)

    connection.commit()
    connection.close()


def create_booking(
    name,
    phone,
    service,
    problem,
    address,
    booking_date,
    booking_time
):
    connection = get_connection()

    cursor = connection.execute("""
        INSERT INTO bookings
        (name, phone, service, problem, address, booking_date, booking_time)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        name,
        phone,
        service,
        problem,
        address,
        booking_date,
        booking_time
    ))

    booking_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return booking_id


def get_all_bookings():
    connection = get_connection()

    bookings = connection.execute("""
        SELECT * FROM bookings
        ORDER BY id DESC
    """).fetchall()

    connection.close()

    return bookings


def update_booking_status(booking_id, status):
    connection = get_connection()

    connection.execute("""
        UPDATE bookings
        SET status = ?
        WHERE id = ?
    """, (status, booking_id))

    connection.commit()
    connection.close()


def get_booking_by_id_and_phone(booking_id, phone):
    connection = get_connection()

    booking = connection.execute("""
        SELECT * FROM bookings
        WHERE id = ? AND phone = ?
    """, (booking_id, phone)).fetchone()

    connection.close()

    return booking


def get_booking_counts():
    connection = get_connection()

    counts = {
        "Pending": 0,
        "Accepted": 0,
        "In Progress": 0,
        "Completed": 0,
        "Rejected": 0
    }

    rows = connection.execute("""
        SELECT status, COUNT(*) AS total
        FROM bookings
        GROUP BY status
    """).fetchall()

    connection.close()

    for row in rows:
        status = row["status"]

        if status in counts:
            counts[status] = row["total"]

    return counts


# =========================
# CHAT FUNCTIONS
# =========================

def create_chat_message(name, phone, message, sender):
    connection = get_connection()

    connection.execute("""
        INSERT INTO chat_messages
        (name, phone, message, sender)
        VALUES (?, ?, ?, ?)
    """, (
        name,
        phone,
        message,
        sender
    ))

    connection.commit()
    connection.close()


def get_chat_messages(phone):
    connection = get_connection()

    messages = connection.execute("""
        SELECT * FROM chat_messages
        WHERE phone = ?
        ORDER BY id ASC
    """, (phone,)).fetchall()

    connection.close()

    return messages


def get_all_chat_messages():
    connection = get_connection()

    messages = connection.execute("""
        SELECT * FROM chat_messages
        ORDER BY id DESC
    """).fetchall()

    connection.close()

    return messages
def get_unread_chat_count():
    connection = get_connection()

    result = connection.execute("""
        SELECT COUNT(*) AS total
        FROM chat_messages
        WHERE sender = 'Customer'
        AND is_read = 0
    """).fetchone()

    connection.close()

    return result["total"]


def mark_chat_messages_read(phone):
    connection = get_connection()

    connection.execute("""
        UPDATE chat_messages
        SET is_read = 1
        WHERE phone = ?
        AND sender = 'Customer'
    """, (phone,))

    connection.commit()
    connection.close()