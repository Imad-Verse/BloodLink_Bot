import sqlite3
import datetime
import logging
from typing import List, Optional, Tuple, Any

from config import DB_NAME

logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self, db_name: str = DB_NAME):
        self.db_name = db_name
        self.conn = None
        self.init_db()

    def connect(self):
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_name, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row  # Access columns by name
        return self.conn

    def init_db(self):
        """Initialize database tables."""
        conn = self.connect()
        cursor = conn.cursor()

        # Users table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            telegram_id INTEGER PRIMARY KEY,
            username TEXT,
            language TEXT DEFAULT 'ar',
            is_donor BOOLEAN DEFAULT 0,
            phone TEXT,
            phone2 TEXT,
            country TEXT,
            state TEXT,
            city TEXT,
            state_id INTEGER,
            daira_id INTEGER,
            city_id INTEGER,
            blood_type TEXT,
            is_visible BOOLEAN DEFAULT 1,
            is_available BOOLEAN DEFAULT 1,
            is_banned BOOLEAN DEFAULT 0,
            joined_at TIMESTAMP,
            last_active TIMESTAMP
        )
        ''')

        # Migrations
        migrations = [
            ("phone2", "TEXT"),
            ("is_banned", "BOOLEAN DEFAULT 0"),
            ("last_active", "TIMESTAMP"),
            ("last_donation", "TIMESTAMP"),
            ("donation_count", "INTEGER DEFAULT 0"),
            ("dnd_settings", "TEXT"),
            ("is_volunteer", "BOOLEAN DEFAULT 0"),
            ("rest_until", "TIMESTAMP") # Auto-Wakeup Date
        ]

        for col, col_type in migrations:
            try:
                cursor.execute(f"ALTER TABLE users ADD COLUMN {col} {col_type}")
                conn.commit()
                logger.info(f"Migrated: added {col} column to users.")
            except sqlite3.OperationalError:
                pass

        # Searches table (for statistics)
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS searches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seeker_id INTEGER,
            blood_type TEXT,
            country TEXT,
            state TEXT,
            city TEXT,
            search_date TIMESTAMP,
            FOREIGN KEY(seeker_id) REFERENCES users(telegram_id)
        )
        ''')

        conn.commit()
        logger.info("Database initialized.")

    def add_or_update_user(self, telegram_id: int, username: str = None, **kwargs):
        """Add a new user or update existing one with partial fields."""
        conn = self.connect()
        cursor = conn.cursor()

        now = datetime.datetime.now()

        # Check if user exists
        cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
        user = cursor.fetchone()

        if user is None:
            # Insert new
            cursor.execute('''
            INSERT INTO users (telegram_id, username, joined_at, last_active)
            VALUES (?, ?, ?, ?)
            ''', (telegram_id, username, now, now))
        
        # Update fields if provided + last_active
        update_data = kwargs.copy()
        update_data['last_active'] = now
        if username:
            update_data['username'] = username

        if update_data:
            set_clause = ", ".join([f"{key} = ?" for key in update_data.keys()])
            values = list(update_data.values())
            values.append(telegram_id)
            cursor.execute(f"UPDATE users SET {set_clause} WHERE telegram_id = ?", values)
        
        conn.commit()

    def get_user(self, telegram_id: int) -> Optional[dict]:
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def get_all_users(self) -> List[int]:
        """Get all user IDs (for broadcast)."""
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute("SELECT telegram_id FROM users")
        rows = cursor.fetchall()
        return [row['telegram_id'] for row in rows]
    
    def ban_user(self, telegram_id: int):
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET is_banned = 1 WHERE telegram_id = ?", (telegram_id,))
        conn.commit()

    def unban_user(self, telegram_id: int):
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET is_banned = 0 WHERE telegram_id = ?", (telegram_id,))
        conn.commit()

    def search_donors(self, blood_type: Any, country: str, state_id: int, city_id: int, daira_id: int = None) -> List[dict]:
        """
        Search for visible, available donors using IDs.
        """
        conn = self.connect()
        cursor = conn.cursor()
        
        # Handle list vs string
        if isinstance(blood_type, str):
            blood_types = [blood_type]
        else:
            blood_types = blood_type
            
        placeholders = ','.join('?' for _ in blood_types)
        
        query = f'''
        SELECT * FROM users 
        WHERE is_donor = 1 
          AND is_visible = 1 
          AND is_available = 1
          AND is_banned = 0
          AND blood_type IN ({placeholders})
          AND country = ?
          AND state_id = ?
        '''
        params = blood_types + [country, state_id]

        if daira_id:
            query += " AND daira_id = ?"
            params.append(daira_id)

        if city_id:
            query += " AND city_id = ?"
            params.append(city_id)
            
        cursor.execute(query, params)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

    def get_invisible_donors(self, blood_type: Any, country: str, state_id: int, city_id: int, daira_id: int = None) -> List[dict]:
        """
        Find donors who match criteria but have is_visible=0 (for notifications).
        Exclude banned users.
        """
        conn = self.connect()
        cursor = conn.cursor()
        
        # Handle list vs string
        if isinstance(blood_type, str):
            blood_types = [blood_type]
        else:
            blood_types = blood_type
            
        placeholders = ','.join('?' for _ in blood_types)
        
        query = "SELECT * FROM users WHERE is_donor = 1 AND is_visible = 0 AND is_available = 1 AND is_banned = 0"
        query += f" AND blood_type IN ({placeholders})"
        query += " AND country = ? AND state_id = ?"
        
        params = blood_types + [country, state_id]
        
        if daira_id:
            query += " AND daira_id = ?"
            params.append(daira_id)

        if city_id:
            query += " AND city_id = ?"
            params.append(city_id)

        cursor.execute(query, params)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

    def log_search(self, seeker_id: int, blood_type: str, country: str, state: str, city: str):
        conn = self.connect()
        cursor = conn.cursor()
        now = datetime.datetime.now()
        # Use simple string to avoid triple quote issues if any
        query = "INSERT INTO searches (seeker_id, blood_type, country, state, city, search_date) VALUES (?, ?, ?, ?, ?, ?)"
        cursor.execute(query, (seeker_id, blood_type, country, state, city, now))
        conn.commit()

    def get_stats(self):
        conn = self.connect()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM users")
        total_users = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM users WHERE is_donor = 1")
        total_donors = cursor.fetchone()[0]
        
        # New Detailed Stats
        cursor.execute("SELECT blood_type, COUNT(*) FROM users WHERE is_donor = 1 GROUP BY blood_type")
        blood_counts = dict(cursor.fetchall())
        
        return {
            "total_users": total_users,
            "total_donors": total_donors,
            "blood_counts": blood_counts
        }

    def get_detailed_stats(self):
        """Get stats suitable for a dashboard."""
        conn = self.connect()
        cursor = conn.cursor()
        
        # Total donors per blood type
        cursor.execute("SELECT blood_type, COUNT(*) FROM users WHERE is_donor = 1 GROUP BY blood_type")
        raw_counts = dict(cursor.fetchall())
        
        # Ensure all types are present
        all_types = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
        stats = {bt: raw_counts.get(bt, 0) for bt in all_types}
        
        return stats

    def get_top_donors(self, limit=5):
        """Get top donors by donation count."""
        conn = self.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT username, phone, donation_count 
            FROM users 
            WHERE is_donor = 1 AND donation_count > 0 
            ORDER BY donation_count DESC 
            LIMIT ?
        ''', (limit,))
        
        return [dict(row) for row in cursor.fetchall()]
    
    def delete_user(self, telegram_id: int):
        conn = self.connect()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM users WHERE telegram_id = ?", (telegram_id,))
        conn.commit()

    def get_users_to_reactivate(self):
        """Get users whose rest period has ended."""
        conn = self.connect()
        cursor = conn.cursor()
        
        now = datetime.datetime.now()
        cursor.execute('''
            SELECT telegram_id, language 
            FROM users 
            WHERE is_donor = 1 
            AND is_available = 0 
            AND rest_until IS NOT NULL 
            AND rest_until <= ?
        ''', (now,))
        
        return [dict(row) for row in cursor.fetchall()]

    def reactivate_donor(self, telegram_id: int):
        """Set user to available and clear rest_until."""
        conn = self.connect()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE users 
            SET is_available = 1, rest_until = NULL 
            WHERE telegram_id = ?
        ''', (telegram_id,))
        conn.commit()

# Global instance
db = DatabaseManager()
