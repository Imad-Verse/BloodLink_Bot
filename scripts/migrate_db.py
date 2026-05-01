
import sqlite3
from config import DB_NAME

def migrate():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        c.execute("ALTER TABLE users ADD COLUMN state_id INTEGER")
        print("Added state_id")
    except: pass
    try:
        c.execute("ALTER TABLE users ADD COLUMN daira_id INTEGER")
        print("Added daira_id")
    except: pass
    try:
        c.execute("ALTER TABLE users ADD COLUMN city_id INTEGER")
        print("Added city_id")
    except: pass
    conn.commit()
    conn.close()

if __name__ == "__main__":
    migrate()
