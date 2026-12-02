import os
import psycopg2

from config import load_local_env

load_local_env()

def connection():
    return psycopg2.connect(
        host="localhost",
        port=5432,
        user="postgres",
        password=os.environ["BILLING_DB_PASSWORD"],
        dbname="record"  # ab postgres nahi, record
    )


def create_menu_table():
    conn = connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS menu (
                    id SERIAL PRIMARY KEY,
                    item_name VARCHAR(100) NOT NULL,
                    price NUMERIC(10, 2) NOT NULL
                )
            """)
        conn.commit()
        print("Menu table ban gaya")
    finally:
        conn.close()


def create_customers_table():
    conn = connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS customers (
                    id SERIAL PRIMARY KEY,
                    phone VARCHAR(20) UNIQUE NOT NULL,
                    points INTEGER NOT NULL DEFAULT 0
                )
            """)
        conn.commit()
        print("Customers table ban gaya")
    finally:
        conn.close()


def initialize_tables():
    create_menu_table()
    create_customers_table()


if __name__ == "__main__":
    from auth import authenticate_admin

    if authenticate_admin():
        initialize_tables()
