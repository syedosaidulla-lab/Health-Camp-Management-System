
import sqlite3

def get_db_connection():
    conn = sqlite3.connect("healthcamp.db")
    conn.row_factory = sqlite3.Row
    return conn


def create_tables():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)

    # Doctors table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            specialization TEXT,
            phone TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Medical camps table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS camps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            location TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            description TEXT,
            latitude REAL,
            longitude REAL
        )
    """)

    # Add map coordinate columns to existing databases
    columns = [row["name"] for row in cursor.execute(
        "PRAGMA table_info(camps)"
    ).fetchall()]

    if "latitude" not in columns:
        cursor.execute("ALTER TABLE camps ADD COLUMN latitude REAL")

    if "longitude" not in columns:
        cursor.execute("ALTER TABLE camps ADD COLUMN longitude REAL")
            # Add appointment management settings to camps
    columns = [row["name"] for row in cursor.execute(
        "PRAGMA table_info(camps)"
    ).fetchall()]

    if "appointment_mode" not in columns:
        cursor.execute("""
            ALTER TABLE camps
            ADD COLUMN appointment_mode TEXT DEFAULT 'Pre-booking'
        """)

    if "max_patients" not in columns:
        cursor.execute("""
            ALTER TABLE camps
            ADD COLUMN max_patients INTEGER DEFAULT 100
        """)
    # Add medical tests offered by each camp
    columns = [row["name"] for row in cursor.execute(
        "PRAGMA table_info(camps)"
    ).fetchall()]

    if "tests" not in columns:
        cursor.execute("""
            ALTER TABLE camps
            ADD COLUMN tests TEXT DEFAULT '[]'
        """)
    # Appointments table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER,
            camp_id INTEGER,
            doctor_id INTEGER,
            status TEXT DEFAULT 'Pending',
            FOREIGN KEY (patient_id) REFERENCES users(id),
            FOREIGN KEY (camp_id) REFERENCES camps(id),
            FOREIGN KEY (doctor_id) REFERENCES doctors(id)
        )
    """)

    # Add registration and token fields to existing appointments
    columns = [row["name"] for row in cursor.execute(
        "PRAGMA table_info(appointments)"
    ).fetchall()]

    if "registration_type" not in columns:
        cursor.execute("""
            ALTER TABLE appointments
            ADD COLUMN registration_type TEXT DEFAULT 'Pre-booking'
        """)

    if "token_number" not in columns:
        cursor.execute("""
            ALTER TABLE appointments
            ADD COLUMN token_number INTEGER
        """)


    # Medical records table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS medical_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER,
            doctor_id INTEGER,
            camp_id INTEGER,
            diagnosis TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES users(id),
            FOREIGN KEY (doctor_id) REFERENCES doctors(id),
            FOREIGN KEY (camp_id) REFERENCES camps(id)
        )
    """)

    conn.commit()
    conn.close()


def create_admin():
    from werkzeug.security import generate_password_hash

    conn = get_db_connection()

    try:
        conn.execute(
            """INSERT INTO users (name, email, password, role)
               VALUES (?, ?, ?, ?)""",
            (
                "System Admin",
                "admin@healthcamp.com",
                generate_password_hash("Admin@123"),
                "admin"
            )
        )
        conn.commit()
        print("Admin account created successfully!")

    except sqlite3.IntegrityError:
        print("Admin account already exists!")

    finally:
        conn.close()


if __name__ == "__main__":
    create_tables()
    create_admin()
    print("Database and tables created successfully!")
