import os
import psycopg2

from config import load_local_env

load_local_env()

def connection():
    try:
        conn = psycopg2.connect(
            host="localhost",
            port=5432,
            user="postgres",
            password=os.environ["BILLING_DB_PASSWORD"],
            dbname="record"
        )
        print("PostgreSQL se connected")
        return conn
    except psycopg2.Error as e:
        print("Connection failed:", e)
        return None


# def autocommit(conn):
#     conn.autocommit = True

#     with conn.cursor() as cursor:
#         cursor.execute("CREATE DATABASE record")

#     print("record database created")


# conn = connection()       # pehle connection ki koshish
# if conn is not None:      # connection bana ho tabhi aage chalega
#     try:
#         autocommit(conn)   # phir record database banane ki koshish
#     except psycopg2.Error as e:
#         print("Database create nahi hua:", e)
#     finally:
#         conn.close()
   
