import requests
import string
import random

BASE_URL = "http://127.0.0.1:8000"

def generate_random_string(length=8):
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))

def run_test():
    username = generate_random_string()
    email = f"{username}@example.com"
    password = "password123"

    print(f"--- 1. Registering new employee: {username} ---")
    reg_response = requests.post(f"{BASE_URL}/register", json={
        "username": username,
        "email": email,
        "password": password,
        "role": "employee"
    })
    print(f"Status: {reg_response.status_code}")
    print(f"Response: {reg_response.json()}\n")
    if reg_response.status_code != 200:
        return

    print("--- 2. Logging in ---")
    login_response = requests.post(f"{BASE_URL}/login", data={
        "username": username,
        "password": password
    })
    print(f"Status: {login_response.status_code}")
    
    if login_response.status_code != 200:
        print(login_response.json())
        return
        
    token = login_response.json()["access_token"]
    print(f"Token obtained: {token[:20]}...\n")

    print("--- 3. Fetching Employee Tasks ---")
    headers = {"Authorization": f"Bearer {token}"}
    tasks_response = requests.get(f"{BASE_URL}/employee/tasks", headers=headers)
    print(f"Status: {tasks_response.status_code}")
    print(f"Response: {tasks_response.json()}\n")


if __name__ == "__main__":
    run_test()
