import sqlite3
import uuid

table_creation_query = """
    DROP TABLE IF EXISTS Newsmaker;

    CREATE TABLE Newsmaker (
        id VARCHAR(36) NOT NULL,
        url TEXT UNIQUE
    );
"""

check_read_query = """
    SELECT COUNT(*) FROM Newsmaker
    WHERE url = ?;
    """

insert_article_query = """
    INSERT INTO Newsmaker
    VALUES (?, ?)
"""

def get_connection():
    conn = sqlite3.connect('newsmaker.db')
    conn.row_factory = sqlite3.Row
    return conn

def create_table():
    with get_connection() as conn:
        cur = conn.cursor()
        try:
            cur.executescript(table_creation_query)
            print('table successfully created')
            return {"success": True}
        except Exception as e:
            print(f"Error Type: {type(e).__name__}")
            print(f"Error Message: {e}")
            return {"success": False, "error": {"type":type(e).__name__, "message": e}}

def log_article(url):
    with get_connection() as conn:
        try:
            conn.execute(insert_article_query, (str(uuid.uuid4()), url))
            return {"success": True}
        except sqlite3.IntegrityError:
            return {"success": False}

if __name__ == '__main__':
    create_table()