import mysql.connector
from mysql.connector import pooling
import os

# Database configuration
# Using defaults for local development; adjust as needed
db_config = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "themis"
}

try:
    connection_pool = pooling.MySQLConnectionPool(
        pool_name="themis_pool",
        pool_size=5,
        **db_config
    )
    print("MySQL Connection Pool created successfully")
except Exception as e:
    print(f"Error creating MySQL connection pool: {e}")
    connection_pool = None

def get_db_connection():
    if connection_pool:
        return connection_pool.get_connection()
    return None

def execute_query(query, params=None, fetch=False):
    conn = get_db_connection()
    if not conn:
        return None
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(query, params or ())
        if fetch:
            result = cursor.fetchall()
        else:
            conn.commit()
            result = cursor.lastrowid
        return result
    except Exception as e:
        print(f"Database Query Error: {e}")
        return None
    finally:
        cursor.close()
        conn.close()

def init_db():
    schema_path = os.path.join(os.path.dirname(__file__), 'sql', 'schema.sql')
    if not os.path.exists(schema_path):
        return
        
    conn = mysql.connector.connect(
        host=db_config["host"],
        user=db_config["user"],
        password=db_config["password"]
    )
    cursor = conn.cursor()
    
    with open(schema_path, 'r') as f:
        sql = f.read()
        # mysql-connector doesn't support multiple statements in one execute easily
        for statement in sql.split(';'):
            if statement.strip():
                cursor.execute(statement)
    
    conn.commit()
    cursor.close()
    conn.close()
    print("Database initialized successfully")

if __name__ == "__main__":
    init_db()
