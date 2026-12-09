AI-Powered Bug Triaging System
An intelligent bug triaging and developer assignment platform that automates issue classification and assignment using Machine Learning, Natural Language Processing (NLP), and GitHub API integration.
The system fetches real-time issues from GitHub repositories, classifies bug severity using a Zero-Shot DistilBERT NLP model, matches developer skills semantically, and automatically assigns issues to the most suitable team members based on skill, experience, and workload.

🚀 Features
AI-based bug severity classification
Smart developer skill matching
Automatic issue assignment
GitHub REST API integration
Real-time notifications using WebSockets
JWT Authentication & Role-Based Access Control
Admin & Employee dashboards
Sprint and workload monitoring
RESTful API architecture using FastAPI
Dynamic zero-shot NLP classification without training datasets

🧠 Machine Learning Approach
This project uses Zero-Shot Classification with:
</> bash
typeform/distilbert-base-uncased-mnli

The model predicts issue severity and developer skill compatibility without requiring labeled training data.
-> Severity Levels
Critical
High
Medium
Low
-> Assignment Logic
Severity-based experience filtering
Semantic skill matching
Workload balancing

🏗️ System Architecture
-> Input Layer
GitHub REST API
User Authentication
Admin Requests
-> Processing Layer
FastAPI Backend
AI Triage Service
Dashboard Service
Notification Service
Authentication Module
-> Output Layer
Dashboard
Sprint Board
Notifications
API Responses
-> Data Layer
SQLite (Development)
PostgreSQL (Production)

⚙️ Workflow
Admin links GitHub repository
System fetches open issues
NLP model classifies issue severity
Developer skills are matched semantically
Developers filtered by experience
Best candidate assigned automatically
Dashboard updated
Real-time notification sent

📂 Project Structure
project/
│
├── auth.py
├── main.py
├── admin_routes.py
├── employee_routes.py
│
├── services/
│   ├── github_service.py
│   ├── triage_service.py
│   ├── dashboard_service.py
│   └── notification_service.py
│
├── tests/
│   ├── test_api.py
│   ├── test_db.py
│   └── verify_dashboard.py
│
├── database/
├── ml_models/
└── requirements.txt

💻 Installation
-> Clone Repository
git clone https://github.com/Jaslin00/Bug-Triage-Project.git
cd Bug-Triage-Project/Bug-Traige-Project
-> Create Virtual Environment
python -m venv venv
-> Activate Environment
venv\Scripts\activate
-> Install Dependencies
pip install -r requirements.txt
-> Run Application Server
uvicorn app.main:app --reload --port 8000

-> API Documentation
http://127.0.0.1:8000/docs

### Running the current version

Start the backend from `Bug-Traige-Project/`. Install its requirements, set
`JWT_SECRET_KEY` to a private random value of at least 32 characters, and keep
that value consistent across restarts. Generate one with
`python -c "import secrets; print(secrets.token_urlsafe(48))"`.
Run `python -m app.provision_admin` in that directory to create or reset an
administrator, then run `uvicorn app.main:app --port 8000`. The API docs are at
`http://localhost:8000/docs`. Startup upgrades existing SQLite assignment tables
in place. Administrator credentials shipped in the demo database are disabled.
Existing browser-only sprint drafts have no recorded owner and are excluded from
shared boards. Re-create any needed drafts under the appropriate employee login.

Run the admin and employee Next.js apps on separate ports. Both accept
`NEXT_PUBLIC_API_BASE_URL` and default to the backend on port 8000.
Use HTTPS for hosted portals and the API so notification sessions use WSS.
