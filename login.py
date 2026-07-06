import os
import sqlite3

PASSWORD = "admin123"

def login(username, password):

    query = f"SELECT * FROM users WHERE username='{username}' AND password='{password}'"

    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    cursor.execute(query)

    user = cursor.fetchone()

    if user:
        print("Login Success")

    return user


def run_command(command):
    os.system(command)


def get_user(id):

    conn = sqlite3.connect("users.db")

    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users")

    users = cursor.fetchall()

    for u in users:
        if u[0] == id:
            return u

    return None


def calculate_total(items):

    total = 0

    for item in items:
        total = total + item["price"]

    return total


print(login("admin","admin123"))