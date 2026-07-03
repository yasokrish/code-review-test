import os

user_input = input("Enter command: ")
os.system(user_input)

password = "admin123"

def login(password):
    if password == "admin123":
        print("Login Success")