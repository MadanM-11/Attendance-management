import sqlite3
import os
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

class DatabaseManager:
    def __init__(self, db_name='attendance.db'):
        self.db_name = db_name
        self.create_tables()

    def create_tables(self):
        """Create necessary tables if they don't exist"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        # Create users table for authentication
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('faculty', 'student')),
                student_id TEXT,
                name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES students (student_id)
            )
        ''')

        # Create students table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                face_encoding BLOB,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Create attendance table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL,
                name TEXT NOT NULL,
                date DATE NOT NULL,
                time TIME NOT NULL,
                confidence REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES students (student_id)
            )
        ''')

        conn.commit()
        conn.close()

        # Create default faculty user if not exists
        self.create_default_faculty()

    def create_default_faculty(self):
        """Create default faculty user"""
        try:
            conn = sqlite3.connect(self.db_name)
            cursor = conn.cursor()

            # Check if faculty user exists
            cursor.execute('SELECT COUNT(*) FROM users WHERE role = ?', ('faculty',))
            count = cursor.fetchone()[0]

            if count == 0:
                # Create default faculty user
                password_hash = generate_password_hash('admin123')
                cursor.execute('''
                    INSERT INTO users (username, password_hash, role, name)
                    VALUES (?, ?, ?, ?)
                ''', ('faculty', password_hash, 'faculty', 'Administrator'))

            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Error creating default faculty: {e}")

    def authenticate_user(self, username, password):
        """Authenticate user and return user info"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute('SELECT id, username, role, student_id, name, password_hash FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user[5], password):
            return {
                'id': user[0],
                'username': user[1],
                'role': user[2],
                'student_id': user[3],
                'name': user[4]
            }
        return None

    def create_student_user(self, student_id, name, password):
        """Create a student user account"""
        try:
            conn = sqlite3.connect(self.db_name)
            cursor = conn.cursor()
            password_hash = generate_password_hash(password)
            cursor.execute('''
                INSERT INTO users (username, password_hash, role, student_id, name)
                VALUES (?, ?, ?, ?, ?)
            ''', (student_id, password_hash, 'student', student_id, name))
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            return False  # Username already exists

    def add_student(self, student_id, name, face_encoding=None):
        """Add a new student to the database"""
        try:
            conn = sqlite3.connect(self.db_name)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO students (student_id, name, face_encoding)
                VALUES (?, ?, ?)
            ''', (student_id, name, face_encoding))
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            return False  # Student ID already exists

    def get_all_students(self):
        """Get all students from database"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute('SELECT student_id, name, face_encoding FROM students')
        students = cursor.fetchall()
        conn.close()
        return students

    def get_student_by_id(self, student_id):
        """Get student by ID"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM students WHERE student_id = ?', (student_id,))
        student = cursor.fetchone()
        conn.close()
        return student

    def mark_attendance(self, student_id, name, confidence=0.0):
        """Mark attendance for a student"""
        today = datetime.now().date()
        current_time = datetime.now().time()

        # Check if attendance already marked today
        if self.check_attendance_today(student_id, today):
            return False  # Already marked

        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO attendance (student_id, name, date, time, confidence)
            VALUES (?, ?, ?, ?, ?)
        ''', (student_id, name, str(today), str(current_time), confidence))
        conn.commit()
        conn.close()
        return True

    def check_attendance_today(self, student_id, date):
        """Check if student has attendance marked for today"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT COUNT(*) FROM attendance
            WHERE student_id = ? AND date = ?
        ''', (student_id, str(date)))
        count = cursor.fetchone()[0]
        conn.close()
        return count > 0

    def get_attendance_report(self, start_date=None, end_date=None):
        """Get attendance report for date range"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()

        if start_date and end_date:
            cursor.execute('''
                SELECT student_id, name, date, time, confidence
                FROM attendance
                WHERE date BETWEEN ? AND ?
                ORDER BY date DESC, time DESC
            ''', (str(start_date), str(end_date)))
        else:
            cursor.execute('''
                SELECT student_id, name, date, time, confidence
                FROM attendance
                ORDER BY date DESC, time DESC
            ''')

        records = cursor.fetchall()
        conn.close()
        return records

    def get_daily_report(self, date):
        """Get attendance report for a specific date"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT student_id, name, time, confidence
            FROM attendance
            WHERE date = ?
            ORDER BY time ASC
        ''', (str(date),))
        records = cursor.fetchall()
        conn.close()
        return records

    def get_student_attendance_history(self, student_id):
        """Get attendance history for a specific student"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT date, time, confidence
            FROM attendance
            WHERE student_id = ?
            ORDER BY date DESC, time DESC
        ''', (student_id,))
        records = cursor.fetchall()
        conn.close()
        return records
