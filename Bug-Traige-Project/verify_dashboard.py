import requests

BASE_URL = "http://localhost:8000"

def register(username, password, role):
    url = f"{BASE_URL}/register"
    data = {"username": username, "email": f"{username}@example.com", "password": password, "role": role}
    response = requests.post(url, json=data)
    print(f"Register {username} ({role}): {response.status_code} - {response.json()}")
    return response.status_code

def login(username, password):
    url = f"{BASE_URL}/login"
    data = {"username": username, "password": password}
    response = requests.post(url, data=data) # Form data
    if response.status_code == 200:
        print(f"Login {username}: Success")
        return response.json()["access_token"]
    print(f"Login {username}: Failed {response.status_code} - {response.text}")
    return None

def link_project(token, owner, repo):
    url = f"{BASE_URL}/projects"
    headers = {"Authorization": f"Bearer {token}"}
    data = {
        "name": f"{repo} Project", 
        "github_owner": owner, 
        "github_repo": repo,
        "status": "ON TRACK",
        "progress": 75,
        "deadline": "2023-12-31T23:59:59"
    }
    response = requests.post(url, json=data, headers=headers)
    print(f"Link Project {repo}: {response.status_code} - {response.json()}")

def check_dashboard(token, endpoint):
    url = f"{BASE_URL}{endpoint}"
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(url, headers=headers)
    print(f"GET {endpoint}: {response.status_code}")
    if response.status_code == 200:
        print(response.json())
    else:
        print(response.text)

# 1. Register Admin
register("admin_user", "pass123", "admin")

# 2. Login Admin
admin_token = login("admin_user", "pass123")

if admin_token:
    # 3. Link Project (Use a small public repo or FastAPI)
    link_project(admin_token, "tiangolo", "fastapi")

# 4. Register Normal Employee
register("normal_user", "pass123", "employee")

# 5. Login Normal Employee
user_token = login("normal_user", "pass123")

if user_token:
    # 6. Check Dashboard (Should work because user can see projects added by admin)
    print("\n--- Verifying Dashboard ---")
    check_dashboard(user_token, "/projects")
    check_dashboard(user_token, "/dashboard/stats")
    # check_dashboard(user_token, "/dashboard/sprint") # Might be large
