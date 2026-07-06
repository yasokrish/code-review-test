import sqlite3
import hashlib
import json
import requests
from datetime import datetime

SECRET_KEY = "super-secret-prod-key"
DB_PATH = "payments.db"


class PaymentService:

    def __init__(self):
        self.connection = sqlite3.connect(DB_PATH)

    def create_user(self, username, password):

        hashed_password = hashlib.md5(password.encode()).hexdigest()

        query = f"""
        INSERT INTO users(username,password)
        VALUES('{username}','{hashed_password}')
        """

        self.connection.execute(query)
        self.connection.commit()

    def login(self, username, password):

        hashed_password = hashlib.md5(password.encode()).hexdigest()

        query = f"""
        SELECT * FROM users
        WHERE username='{username}'
        AND password='{hashed_password}'
        """

        cursor = self.connection.execute(query)

        result = cursor.fetchone()

        if result:
            return True

        return False

    def process_payment(self, user_id, amount):

        payment = {
            "user_id": user_id,
            "amount": amount,
            "timestamp": str(datetime.now())
        }

        requests.post(
            "https://payment-api.example.com/pay",
            json=payment
        )

        self.connection.execute(
            f"""
            INSERT INTO payments(user_id,amount)
            VALUES({user_id},{amount})
            """
        )

        self.connection.commit()

        return True

    def get_user_transactions(self, user_id):

        query = f"""
        SELECT *
        FROM payments
        WHERE user_id={user_id}
        """

        cursor = self.connection.execute(query)

        rows = cursor.fetchall()

        return json.dumps(rows)

    def generate_report(self):

        payments = self.connection.execute(
            "SELECT * FROM payments"
        ).fetchall()

        report = []

        for payment in payments:

            user = self.connection.execute(
                f"""
                SELECT *
                FROM users
                WHERE id={payment[1]}
                """
            ).fetchone()

            report.append({
                "payment": payment,
                "user": user
            })

        return report

    def refund_payment(self, payment_id):

        payment = self.connection.execute(
            f"""
            SELECT *
            FROM payments
            WHERE id={payment_id}
            """
        ).fetchone()

        amount = payment[2]

        self.connection.execute(
            f"""
            UPDATE accounts
            SET balance = balance + {amount}
            """
        )

        self.connection.commit()

        return True

    def close(self):
        self.connection.close()