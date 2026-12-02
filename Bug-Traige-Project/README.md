# Bug Triage API

A comprehensive **AI-powered Bug Triage System** with Role-Based Access Control (RBAC). This system automatically classifies GitHub issues by severity and intelligently assigns them to the most suitable team members based on their skills and workload.

---

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [API Endpoints](#api-endpoints)
- [Database Schema](#database-schema)
- [AI/ML Components](#aiml-components)
- [Deployment](#deployment)

---

## 🎯 Overview

### What This System Does

1. **Fetches Issues** from any GitHub repository
2. **Classifies Severity** using AI (CRITICAL, HIGH, MED, LOW)
3. **Matches Skills** to find the best employee for each issue
4. **Assigns Issues** and tracks workload
5. **Provides Dashboard** with real-time metrics

### User Roles

| Role | Permissions |
|------|-------------|
| **Admin** | Full access: Add employees, link projects, view dashboard, manage settings |
| **User** | Limited: Triage issues, view assignments |

---

## 🏗 Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Frontend UI   │────▶│   FastAPI API   │────▶│  SQLite/Postgres│
│  (React/Next)   │     │   (Python)      │     │   Database      │
└─────────────────┘     └────────┬────────┘     └─────────────────┘
                                 │
                        ┌────────▼────────┐
                        │  ML Model       │
                        │  (Transformers) │
                        └────────┬────────┘
                                 │
                        ┌────────▼────────┐
                        │   GitHub API    │
                        └─────────────────┘
```

---

## ✨ Features

### Core Features
- ✅ **AI-Powered Triage** - Zero-shot classification using DistilBERT
- ✅ **Skill Matching** - Matches issue keywords to employee specializations
- ✅ **Workload Balancing** - Tracks employee assignment load
- ✅ **GitHub Integration** - Sync issues directly from repositories

### Admin Portal
- ✅ **Employee Management** - Add/view employees with skills
- ✅ **Issue Assignment** - Manual assignment with drag-drop UI support
- ✅ **Performance Dashboard** - Team velocity, satisfaction metrics
- ✅ **Activity Feed** - Track all actions in the system
- ✅ **Messaging** - Send messages to team members
- ✅ **Settings** - Notification preferences, password change

### Security
- ✅ **JWT Authentication** - Secure token-based auth
- ✅ **Role-Based Access** - Admin vs User permissions
- ✅ **Password Hashing** - bcrypt encryption

---

## 🛠 Tech Stack

| Component | Technology |
|-----------|------------|
| **Backend** | FastAPI (Python 3.11+) |
| **Database** | SQLAlchemy + SQLite (dev) / PostgreSQL (prod) |
| **AI/ML** | Hugging Face Transformers, PyTorch |
| **Auth** | JWT (python-jose), bcrypt (passlib) |
| **External API** | GitHub REST API |

---

## 📁 Project Structure

```
Bug-Triage-Project/
├── app/
│   ├── main.py              # FastAPI application entry point
│   ├── admin_routes.py      # Admin Portal API endpoints
│   ├── auth.py              # JWT authentication logic
│   ├── database.py          # SQLAlchemy database setup
│   ├── models.py            # Pydantic models (API schemas)
│   ├── models_db.py         # SQLAlchemy models (DB tables)
│   ├── data.py              # Static data (legacy)
│   └── services/
│       ├── github_service.py    # GitHub API integration
│       ├── triage_service.py    # AI classification logic
│       └── dashboard_service.py # Dashboard metrics
├── ml_models/               # Cached ML models (auto-downloaded)
├── requirements.txt         # Python dependencies
├── render.yaml              # Deployment configuration
├── API_DOCUMENTATION.md     # Detailed API docs
└── README.md                # This file
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.11+
- Git

### Installation

```bash
# Clone repository
git clone https://github.com/yourusername/bug-triage-api.git
cd bug-triage-api

# Create virtual environment
python -m venv venv

# Activate (Windows)
.\venv\Scripts\activate

# Activate (Linux/Mac)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Run the Server

```bash
uvicorn app.main:app --reload --port 8001
```

Visit: `http://localhost:8001/docs` for Swagger UI

### Default Credentials
- **Username**: `admin`
- **Password**: `admin123`

---

## 📚 API Endpoints

### Quick Reference

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| POST | `/register` | Create new user | Public |
| POST | `/login` | Get JWT token | Public |
| GET | `/employees` | List employees (for triage) | User |
| POST | `/triage` | AI triage issues | User |
| POST | `/projects` | Link GitHub repo | Admin |
| GET | `/projects` | List projects | User |
| GET | `/dashboard/stats` | Aggregated metrics | User |
| GET | `/admin/employees` | Full employee list | Admin |
| POST | `/admin/employees` | Add employee | Admin |
| GET | `/admin/issues/unassigned` | Unassigned issues | Admin |
| POST | `/admin/issues/{id}/assign` | Assign issue | Admin |
| POST | `/admin/issues/sync` | Sync from GitHub | Admin |
| GET | `/employee/tasks` | Get assigned tasks | Employee |
| PUT | `/employee/tasks/{id}/status` | Update task status | Employee |
| WS | `/ws/notifications/{id}`| Live notifications | Employee |

See [API_DOCUMENTATION.md](API_DOCUMENTATION.md) for core/admin details and [EMPLOYEE_API_DOCUMENTATION.md](EMPLOYEE_API_DOCUMENTATION.md) for employee portal & WebSockets.

---

## 🗄 Database Schema

### Tables

| Table | Description |
|-------|-------------|
| `users` | User accounts with roles |
| `employees` | Team members with skills |
| `projects` | Linked GitHub repositories |
| `issue_assignments` | Triaged issues with assignments |
| `activities` | Audit log of all actions |
| `messages` | Internal messaging |

### Key Relationships

```
projects ──┬── issue_assignments
           │
employees ─┴── issue_assignments
           │
users ─────┴── messages
```

---

## 🤖 AI/ML Components

### Severity Classification

**Model**: `typeform/distilbert-base-uncased-mnli`  
**Type**: Zero-Shot Classification  
**Labels**: critical, major, minor, trivial

The model analyzes issue title and body text to predict severity without requiring labeled training data.

### Skill Matching

Uses the same model to match issue text against employee specializations:
1. Collects all specializations from candidate employees
2. Runs zero-shot classification with specializations as labels
3. Assigns issue to employee with highest matching skill

### Experience Level Logic

| Severity | Required Level |
|----------|---------------|
| CRITICAL | Senior only |
| MAJOR | Senior or Junior |
| MINOR | Junior or Trainee |
| TRIVIAL | Trainee only |

---

## 🌐 Deployment

### Render.com (Recommended)

1. Push code to GitHub
2. Create Web Service on Render
3. Connect your repository
4. Render auto-detects `render.yaml`

### Environment Variables (Production)

```
SECRET_KEY=your-secure-random-key
DATABASE_URL=postgresql://...
GITHUB_TOKEN=ghp_...
```

### Important Notes

- **Free Tier**: Server sleeps after 15min inactivity
- **SQLite**: Data resets on restart (use PostgreSQL for production)
- **First Load**: ML model download takes 1-2 minutes

---

## 📝 License

MIT License

---

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push branch (`git push origin feature/amazing`)
5. Open Pull Request

---

*Built with ❤️ for efficient bug management*
