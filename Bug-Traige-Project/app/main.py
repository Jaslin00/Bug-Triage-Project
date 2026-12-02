from fastapi import FastAPI, HTTPException, Request, Depends, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from typing import List, Optional
from datetime import timedelta, datetime
from sqlalchemy.orm import Session

from app.services.github_service import fetch_issues
from app.services.triage_service import triage_issues
from app.models import Assignment, Employee, APIResponse, ErrorDetail, Token, User, Project, ExperienceLevel
from app.auth import create_access_token, get_current_active_user, get_current_admin_user, ACCESS_TOKEN_EXPIRE_MINUTES, get_user, verify_password, get_password_hash
from app.database import engine, get_db, Base, SessionLocal
from app.models_db import UserDB, ProjectDB, UserRole, EmployeeDB, MessageDB, ActivityDB, IssueAssignmentDB
from app.services.dashboard_service import get_dashboard_stats, get_sprint_board
from app.services.github_service import fetch_pull_requests
from app.services.notification_service import manager
from app.admin_routes import router as admin_router
from app.employee_routes import router as employee_router

# Ensure tables exist
Base.metadata.create_all(bind=engine)

# API Tags for Swagger Documentation
tags_metadata = [
    {"name": "Authentication", "description": "User registration and login"},
    {"name": "Bug Triage", "description": "AI-powered issue classification and assignment"},
    {"name": "Projects", "description": "GitHub project linking and management"},
    {"name": "Dashboard", "description": "Performance metrics and sprint boards"},
]

app = FastAPI(
    title="Bug Triage API",
    description="AI-powered Bug Triage System with Role-Based Access Control and Employee Portal.",
    version="1.3.0",
    openapi_tags=tags_metadata
)

# Include Admin Portal routes
app.include_router(admin_router)
app.include_router(employee_router)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_db_client():
    db = SessionLocal()
    try:
        # Create default admin if not exists
        admin = db.query(UserDB).filter(UserDB.username == "admin").first()
        if not admin:
            print("Creating default admin user...")
            hashed_password = get_password_hash("admin123")
            new_admin = UserDB(
                username="admin",
                email="admin@example.com",
                hashed_password=hashed_password,
                role=UserRole.ADMIN
            )
            db.add(new_admin)
            db.commit()
            print("Default admin created: admin / admin123")
            
        # Ensure all registered employees have an EmployeeDB record
        registered_employees = db.query(UserDB).filter(UserDB.role == "employee").all()
        for user in registered_employees:
            existing_emp = db.query(EmployeeDB).filter(EmployeeDB.email == user.email).first()
            if not existing_emp:
                print(f"Creating missing Employee profile for {user.username}...")
                new_emp = EmployeeDB(
                    name=user.username,
                    email=user.email,
                    role_title="Developer",
                    department="Engineering"
                )
                db.add(new_emp)
        db.commit()
        
    finally:
        db.close()

class TriageRequest(BaseModel):
    owner: str
    repo: str
    token: Optional[str] = None
    limit: int = 5 

class UserCreate(BaseModel):
    username: str
    email: str
    password: str
    role: str = "employee" # Default to employee

class ProjectCreate(BaseModel):
    name: str # e.g. "Mobile API"
    description: Optional[str] = None
    github_owner: str
    github_repo: str
    status: str = "ON TRACK"
    deadline: Optional[datetime] = None
    progress: int = 0

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "message": exc.detail,
            "data": None,
            "error": {
                "code": exc.status_code,
                "type": "HTTP_ERROR",
                "description": exc.detail
            }
        },
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={
            "message": "An unexpected error occurred.",
            "data": None,
            "error": {
                "code": 500,
                "type": "INTERNAL_SERVER_ERROR",
                "description": str(exc)
            }
        },
    )

@app.post("/register", response_model=APIResponse, tags=["Authentication"])
def register_user(user: UserCreate, db: Session = Depends(get_db)):
    db_user = get_user(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
        
    db_email = db.query(UserDB).filter(UserDB.email == user.email).first()
    if db_email:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Validate role
    if user.role not in ["employee", "admin"]:
         raise HTTPException(status_code=400, detail="Invalid role. Must be 'employee' or 'admin'")

    hashed_password = get_password_hash(user.password)
    new_user = UserDB(
        username=user.username, 
        email=user.email, 
        hashed_password=hashed_password,
        role=user.role
    )
    db.add(new_user)
    
    # Auto-create Employee profile if they are registering as an employee
    if user.role == "employee":
        existing_emp = db.query(EmployeeDB).filter(EmployeeDB.email == user.email).first()
        if not existing_emp:
            new_emp = EmployeeDB(
                name=user.username,
                email=user.email,
                role_title="Developer",
                department="Engineering"
            )
            db.add(new_emp)

    db.commit()
    db.refresh(new_user)
    return APIResponse(message=f"User registered successfully as {user.role}.", data={"username": new_user.username, "role": new_user.role})

@app.post("/login", response_model=Token, tags=["Authentication"])
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = get_user(db, form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer", "role": user.role}

# --- Dashboard & Projects APIs ---

@app.post("/projects", response_model=APIResponse, tags=["Projects"])
def link_project(project: ProjectCreate, current_user: UserDB = Depends(get_current_admin_user), db: Session = Depends(get_db)):
    # Check if exists
    existing = db.query(ProjectDB).filter(ProjectDB.github_owner == project.github_owner, ProjectDB.github_repo == project.github_repo).first()
    if existing:
        raise HTTPException(status_code=400, detail="Project already linked")
        
    new_project = ProjectDB(**project.dict())
    db.add(new_project)
    db.commit()
    db.refresh(new_project)
    return APIResponse(message="Project linked successfully.", data={"id": new_project.id, "name": new_project.name})

@app.get("/projects", response_model=APIResponse, tags=["Projects"])
def list_projects(current_user: UserDB = Depends(get_current_active_user), db: Session = Depends(get_db)):
    db_projects = db.query(ProjectDB).all()
    result = []
    for p in db_projects:
        # Check if project has any assigned issues
        has_assigned = db.query(IssueAssignmentDB).filter(
            IssueAssignmentDB.project_id == p.id,
            IssueAssignmentDB.employee_id.isnot(None)
        ).first() is not None
        
        project_data = {
            "id": p.id,
            "name": p.name,
            "description": p.description,
            "github_owner": p.github_owner,
            "github_repo": p.github_repo,
            "created_at": p.created_at,
            "status": p.status,
            "deadline": p.deadline,
            "progress": p.progress,
            "assigned": has_assigned
        }
        result.append(project_data)
    return APIResponse(message="Projects retrieved.", data=result)

@app.get("/dashboard/stats", response_model=APIResponse, tags=["Dashboard"])
def dashboard_stats(current_user: UserDB = Depends(get_current_active_user), db: Session = Depends(get_db)):
    # In a real scenario, use user's github token if stored, or a system token
    # For now, we assume public repos or rate limited access
    stats = get_dashboard_stats(db)
    return APIResponse(message="Dashboard stats retrieved.", data=stats)

@app.get("/dashboard/sprint", response_model=APIResponse, tags=["Dashboard"])
def dashboard_sprint(project_id: Optional[int] = None, current_user: UserDB = Depends(get_current_active_user), db: Session = Depends(get_db)):
    board = get_sprint_board(db, project_id)
    return APIResponse(message="Sprint board retrieved.", data=board)

@app.get("/pull-requests", response_model=APIResponse, tags=["Dashboard"])
def list_pull_requests(current_user: UserDB = Depends(get_current_active_user), db: Session = Depends(get_db)):
    # For simplicity, fetch PRs from all linked projects and aggregate
    projects = db.query(ProjectDB).all()
    all_prs = []
    for p in projects:
        try:
             prs = fetch_pull_requests(p.github_owner, p.github_repo, limit=5)
             for pr in prs:
                 pr["project_name"] = p.name # Add context
                 all_prs.append(pr)
        except:
            continue
    return APIResponse(message="Pull requests retrieved.", data=all_prs)

@app.get("/", response_model=APIResponse)
def read_root():
    return APIResponse(message="Welcome to the Bug Triage API", data={"status": "running"})

@app.get("/employees", response_model=APIResponse, tags=["Bug Triage"])
def get_employees(current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Get employees who have self-registered from UserDB"""
    user_employees = db.query(UserDB).filter(UserDB.role == "employee").all()
    result = []
    for user in user_employees:
        emp = db.query(EmployeeDB).filter(EmployeeDB.email == user.email).first()
        efficiency = emp.efficiency_score if emp else 0.0
        exp_level = "senior" if efficiency > 80 else "junior" if efficiency > 50 else "trainee"
        result.append({
            "id": str(emp.id) if emp else "-1",
            "name": user.username,
            "experience_level": exp_level,
            "specializations": emp.specializations.split(",") if emp and emp.specializations else []
        })
    return APIResponse(message="Employees retrieved successfully.", data=result)

@app.post("/triage", response_model=APIResponse, tags=["Bug Triage"])
async def triage_repo_issues(request: TriageRequest, current_user: User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Triage issues using registered employees from database and save assignments"""
    
    # First, check if project exists - if not, create it
    project = db.query(ProjectDB).filter(
        ProjectDB.github_owner == request.owner,
        ProjectDB.github_repo == request.repo
    ).first()
    
    if not project:
        project = ProjectDB(
            name=f"{request.repo}",
            github_owner=request.owner,
            github_repo=request.repo
        )
        db.add(project)
        db.commit()
        db.refresh(project)
    
    issues = fetch_issues(request.owner, request.repo, request.token, request.limit)
    
    if not issues:
        return APIResponse(message="No issues found to triage.", data=[])
    
    # Get registered employees from UserDB
    user_employees = db.query(UserDB).filter(UserDB.role == "employee").all()
    if not user_employees:
        raise HTTPException(status_code=400, detail="No registered employees found. Users must register as employees first.")
    
    # Convert to triage format
    employees = []
    for user in user_employees:
        emp = db.query(EmployeeDB).filter(EmployeeDB.email == user.email).first()
        # Ensure we have an EmployeeDB record for the user if it's missing (shouldn't happen with sync logic)
        if not emp:
            emp = EmployeeDB(name=user.username, email=user.email, role_title="Developer", department="Engineering")
            db.add(emp)
            db.commit()
            db.refresh(emp)
            
        exp_level = ExperienceLevel.SENIOR if emp.efficiency_score > 80 else ExperienceLevel.JUNIOR if emp.efficiency_score > 50 else ExperienceLevel.TRAINEE
        employees.append(Employee(
            id=str(emp.id),
            name=user.username,
            experience_level=exp_level,
            specializations=emp.specializations.split(",") if emp.specializations else []
        ))
    
    from app.services.triage_service import triage_issues_with_employees
    assignments = triage_issues_with_employees(issues, employees)
    
    # Save assignments to database
    saved_count = 0
    for assignment in assignments:
        issue = assignment.issue
        assigned_emp = assignment.assigned_to
        
        # Check if issue already exists in DB
        existing = db.query(IssueAssignmentDB).filter(
            IssueAssignmentDB.github_issue_id == issue.id
        ).first()
        
        if not existing:
            # Determine priority from severity
            priority_map = {"critical": "CRITICAL", "major": "HIGH", "minor": "MED", "trivial": "LOW"}
            priority = priority_map.get(str(issue.severity).lower() if issue.severity else "minor", "MED")
            
            new_assignment = IssueAssignmentDB(
                github_issue_id=issue.id,
                github_issue_number=issue.id,
                title=issue.title,
                labels=",".join(issue.labels) if issue.labels else "",
                priority=priority,
                project_id=project.id,
                employee_id=int(assigned_emp.id) if assigned_emp else None,
                status="UNASSIGNED",
                assigned_at=datetime.utcnow() if assigned_emp else None
            )
            db.add(new_assignment)
            saved_count += 1
        else:
            # If issue exists but is unassigned, assign it now
            if existing.employee_id is None and assigned_emp:
                existing.employee_id = int(assigned_emp.id)
                existing.status = "UNASSIGNED"
                existing.assigned_at = datetime.utcnow()
                saved_count += 1
                
        # Update employee workload and send notification
        if assigned_emp:
            emp_id = int(assigned_emp.id)
            emp_db = db.query(EmployeeDB).filter(EmployeeDB.id == emp_id).first()
            if emp_db:
                assigned_count = db.query(IssueAssignmentDB).filter(
                    IssueAssignmentDB.employee_id == emp_db.id,
                    IssueAssignmentDB.status != "DONE"
                ).count()
                # If it's a new assignment or updated assignment, workload increases
                emp_db.workload = min(100, (assigned_count) * 25)
            
            # Create message persistence
            new_msg = MessageDB(
                sender_id=current_user.id,
                recipient_id=emp_id,
                subject="AI Triage: New Issue Assigned",
                content=f"You have been assigned issue #{issue.id}: {issue.title}"
            )
            db.add(new_msg)
            db.commit() # Need to commit to get the ID
            
            # Send real-time notification
            import asyncio
            asyncio.create_task(manager.send_personal_message(emp_id, {
                "event": "new_assignment",
                "title": "AI Triage: New Issue Assigned",
                "message": f"You have been assigned issue #{issue.id}: {issue.title}",
                "issue_id": issue.id,
                "message_id": new_msg.id
            }))
    
    db.commit()
    
    return APIResponse(
        message=f"Issues triaged successfully. {saved_count} new assignments saved to database.",
        data=assignments
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
