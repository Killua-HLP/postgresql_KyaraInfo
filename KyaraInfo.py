import os
import csv
from contextlib import contextmanager
from typing import Any, cast
from dotenv import load_dotenv

import psycopg2
import psycopg2.extras

load_dotenv()
DB_URL = os.getenv(
    "DB_URL", "postgresql://#user_name:#password@localhost:port/user_db")

if not DB_URL:
    raise RuntimeError("DB_URL enviroment variable must be set")


@contextmanager
def get_conn():
    conn = psycopg2.connect(
        DB_URL, cursor_factory=psycopg2.extras.RealDictCursor
    )
    try:
        yield conn
        conn.commit()
    except RuntimeError:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn = conn.cursor()
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users(
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                age INTEGER,
                hobby TEXT NOT NULL,
                personality TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE
                )
            """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_users_name
            ON users (name);
            """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_users_age
            ON users (age);
            """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_users_hobby
            ON users (hobby);
            """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_users_personality
            ON users (personality);
            """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_users_email
            ON users (email);
            """)


def add_user(name: str, age: int, hobby: str, personality: str, email: str):
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO users (name, age, hobby, personality, email)
                VALUES (%s, %s, %s, %s, %s)""", (name, age, hobby, personality, email))
            print(f"\n{name} {age} {hobby} {personality} {email} has been Added!!")
    except psycopg2.IntegrityError:
        print(f"ERROR! {email} is already exits!")


def update_user(id, name, age, hobby, personality, email):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("""
            UPDATE users SET
            name = %s,
            age = %s,
            hobby = %s,
            personality = %s,
            email = %s, 
            WHERE id = %s""", (name, age, hobby, personality, email, id))

        if cur.rowcount == 0:
            print(f"There is no user {id} bro!")
        else:
            print(f"Successfully Changed {name} to {name} ")


def delete_user(id):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("""
            DELETE FROM users WHERE id = %s""", (id))

        if cur.rowcount == 0:
            print(f"There is no {id} bro!!")
        else:
            print(f"{id} has been Successfully Deleted!!")


def search_user(query):
    with get_conn() as conn:
        like = f"%{query}%"
        cur = conn.cursor()
        cur.execute("""
            SELECT * FROM users WHERE
            name LIKE %s
            OR age::test LIKE %s
            OR hobby LIKE %s
            OR personality LIKE %s
            OR email LIKE %s
            """, (like, like, like, like, like))
        rows = cast(list[dict[str, Any]], cur.fetchall())

        if not rows:
            print("There is nothing bro!!")

        for row in rows:
            print(
                f"{row['id']} {row['name']} {row['age']} {row['hobby']} {row['personality']} {row['email']}\n")


def show_user():
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users")

        rows = cast(list[dict[str, Any]], cur.fetchall())

        if not rows:
            print("There is nothing bro! Add some Data!")

        for row in rows:
            print(
                f"{row['id']} {row['name']} {row['age']} {row['hobby']} {row['personality']} {row['email']}\n")


def get_user(id: int) -> dict[str, Any] | None:
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE id = %s", (id,))
        return cast(dict[str, Any] | None, cur.fetchone())


def show_page(page: int = 1, per_page: int = 3):
    offset = (page - 1) * per_page

    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT COUNT (*) as count FROM users")
        count_row = cast(dict[str, Any], cur.fetchall())
        total = int(count_row['count']) if count_row is not None else 0
        cur.execute("SELECT * FROM users LIMIT %s OFFSET %s",
                    (per_page, offset))

        rows = cast(list[dict[str, Any]], cur.fetchall())

        total_page = -(-total // per_page)
        print(f"{page}/{total_page} total:{total}")

        for row in rows:
            print(
                f"{row['id']} {row['name']} {row['age']} {row['hobby']} {row['personality']} {row['email']}\n")


def export_csv(file_name: str = "Kyara_info.csv"):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users")
        rows = cast(list[dict[str, Any]], cur.fetchall())

    with open(file_name, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(['id', 'name', 'age', 'hobby', 'personality', 'email'])

        for row in rows:
            writer.writerow([row['id'], row['name'], row['age'],
                            row['hobby'], row['personality'], row['email']])

    print(f"{len(rows)} record {file_name} exported!\n")


def menu():
    init_db()

    while True:
        print("===============MAIN MENU==================\n")
        print("Choose the Options!")
        print("1: Show all user")
        print("2: Add user")
        print("3: Update data")
        print("4: Search user")
        print("5: Delete user")
        print("6: Export CSV")
        print("7: Quit")

        choice = input("\n>").strip()

        if choice == "1":
            show_user()
        elif choice == "2":
            name = input("Enter the name: ")
            age = int(input("Enter the age: "))
            hobby = input("Enter the hobby: ")
            personality = input("Enter the personality: ")
            email = input("Enter the email: ")
            add_user(name, age, hobby, personality, email)
        elif choice == "3":
            id = int(input("Enter the id: "))
            row = get_user(id)
            if not row:
                print(f"There is no {id} bro!!")
                continue
            print(
                f"Current: {row['name']} {row['age']} {row['hobby']}\n{row['personality']} {row['email']}")
            name = input("Enter the name: ")
            age = int(input("Enter the age: "))
            hobby = input("Enter the hobby: ")
            personality = input("Enter the personality: ")
            email = input("Enter the email: ")
            update_user(id, name, int(age), hobby, personality, email)
        elif choice == "4":
            query = input("Enter the id or name or email: ")
            search_user(query)
        elif choice == "5":
            id = int(input("Enter the id to delete: "))
            delete_user(id)
        elif choice == "6":
            export_csv()
        elif choice == "7":
            print("39---Matana!")
            break
        else:
            print("Invalid Opption!")


if __name__ == "__main__":
    menu()
