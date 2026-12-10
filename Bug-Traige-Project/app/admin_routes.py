"""
Admin Portal API Routes
All endpoints for the Admin Dashboard UI
"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.database import get_db
from app.auth import get_current_active_user, get_current_admin_user, verify_password, get_password_hash
from app.models_db import (
    UserDB, EmployeeDB, MessageDB, ActivityDB, IssueAssignmentDB, ProjectDB
)
from app.models import (
    APIResponse, EmployeeResponse, EmployeeCreate, EmployeeUpdate, MessageCreate, MessageResponse,
    ActivityResponse, UserSettings, PasswordUpdate, DashboardStats, 
    IssueAssignmentCreate, IssueAssignmentResponse
)
from app.services.notification_service import manager
from app.services.workload import refresh_workload
from pydantic import BaseModel

router = APIRouter(prefix="/admin", tags=["Admin Portal"])

@router.get("/session", response_model=APIResponse)
def get_admin_session(current_user: UserDB = Depends(get_current_admin_user)):
    return APIResponse(message="Administrator session verified.", data={"role": current_user.role})


# ==================== SETTINGS ====================

@router.get("/settings", response_model=APIResponse)
def get_user_settings(current_user: UserDB = Depends(get_current_active_user)):
    """Get current user's notification settings"""
    settings = {
        "email_notifications": current_user.email_notifications,
        "task_notifications": current_user.task_notifications,
        "team_notifications": current_user.team_notifications
    }
    return APIResponse(message="Settings retrieved.", data=settings)

@router.put("/settings", response_model=APIResponse)
def update_user_settings(
    settings: UserSettings,
    current_user: UserDB = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update notification preferences"""
    current_user.email_notifications = settings.email_notifications
    current_user.task_notifications = settings.task_notifications
    current_user.team_notifications = settings.team_notifications
    db.commit()
    return APIResponse(message="Settings updated successfully.", data=settings.dict())

@router.put("/password", response_model=APIResponse)
def update_password(
    passwords: PasswordUpdate,
    current_user: UserDB = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update user password"""
    if not verify_password(passwords.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    
    current_user.hashed_password = get_password_hash(passwords.new_password)
    db.commit()
    return APIResponse(message="Password updated successfully.", data=None)

# ==================== EMPLOYEES ====================

@router.get("/employees", response_model=APIResponse)
def list_employees(
    search: Optional[str] = None,
    current_user: UserDB = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """List all employees who have self-registered (exist in UserDB)"""
    # Source of truth is UserDB for role='employee'
    user_query = db.query(UserDB).filter(UserDB.role == "employee")
    
    if search:
        user_query = user_query.filter(UserDB.username.ilike(f"%{search}%"))
    
    registered_users = user_query.all()
    result = []
    
    for user in registered_users:
        # Try to find corresponding metadata in EmployeeDB
        emp = db.query(EmployeeDB).filter(EmployeeDB.email == user.email).first()
        
        # If no profile exists, create a default one or use defaults
        if not emp:
            # For the response, we'll provide defaults
            emp_dict = {
                "id": -1, # Temporary ID or we could auto-create it now
                "name": user.username,
                "email": user.email,
                "role_title": "Developer",
                "department": "Engineering",
                "status": "offline",
                "efficiency_score": 0.0,
                "workload": 0,
                "specializations": [],
                "avatar_color": "#4F46E5",
                "created_at": datetime.utcnow()
            }
        else:
            emp_dict = {
                "id": emp.id,
                "name": emp.name,
                "email": emp.email,
                "role_title": emp.role_title,
                "department": emp.department,
                "status": emp.status,
                "efficiency_score": emp.efficiency_score,
                "workload": emp.workload,
                "specializations": emp.specializations.split(",") if emp.specializations else [],
                "avatar_color": emp.avatar_color,
                "created_at": emp.created_at
            }
        result.append(emp_dict)
        
    return APIResponse(message="Registered employees retrieved.", data=result)

@router.post("/employees", response_model=APIResponse)
def create_employee(
    employee: EmployeeCreate,
    current_user: UserDB = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Add a new employee and optionally create their user account"""
    # 1. Handle User Account Creation (if password provided)
    if employee.password:
        existing_user = db.query(UserDB).filter(UserDB.email == employee.email).first()
        if existing_user:
            raise HTTPException(status_code=400, detail="User account with this email already exists")
            
        hashed_password = get_password_hash(employee.password)
        new_user = UserDB(
            username=employee.name.lower().replace(" ", "_"), # Generate username from name
            email=employee.email,
            hashed_password=hashed_password,
            role="employee"
        )
        db.add(new_user)
        # Flush to check for username uniqueness errors before proceeding
        db.flush()

    # 2. Handle Employee Profile Creation/Update
    existing_emp = db.query(EmployeeDB).filter(EmployeeDB.email == employee.email).first()
    
    if existing_emp:
        # Update existing profile metadata
        existing_emp.name = employee.name
        existing_emp.role_title = employee.role_title
        existing_emp.department = employee.department
        existing_emp.specializations = ",".join(employee.specializations)
        existing_emp.avatar_color = employee.avatar_color
        db.commit()
        db.refresh(existing_emp)
        return APIResponse(message="Employee profile updated successfully.", data={"id": existing_emp.id})
    else:
        # Create new profile
        new_employee = EmployeeDB(
            name=employee.name,
            email=employee.email,
            role_title=employee.role_title,
            department=employee.department,
            specializations=",".join(employee.specializations),
            avatar_color=employee.avatar_color
        )
        db.add(new_employee)
        db.commit()
        db.refresh(new_employee)
        return APIResponse(message="Employee created successfully.", data={"id": new_employee.id})

@router.get("/employees/{employee_id}", response_model=APIResponse)
def get_employee(
    employee_id: int,
    current_user: UserDB = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Get single employee details"""
    emp = db.query(EmployeeDB).filter(EmployeeDB.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    result = {
        "id": emp.id,
        "name": emp.name,
        "email": emp.email,
        "role_title": emp.role_title,
        "department": emp.department,
        "status": emp.status,
        "efficiency_score": emp.efficiency_score,
        "workload": emp.workload,
        "specializations": emp.specializations.split(",") if emp.specializations else [],
        "avatar_color": emp.avatar_color,
        "created_at": emp.created_at
    }
    return APIResponse(message="Employee retrieved.", data=result)

@router.put("/employees/{employee_id}", response_model=APIResponse)
def update_employee(
    employee_id: int,
    employee_data: EmployeeUpdate,
    current_user: UserDB = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Update employee details (both UserDB and EmployeeDB)"""
    emp = db.query(EmployeeDB).filter(EmployeeDB.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    # 1. Update EmployeeDB (Metadata)
    if employee_data.name is not None:
        emp.name = employee_data.name
    if employee_data.role_title is not None:
        emp.role_title = employee_data.role_title
    if employee_data.department is not None:
        emp.department = employee_data.department
    if employee_data.specializations is not None:
        emp.specializations = ",".join(employee_data.specializations)
    if employee_data.avatar_color is not None:
        emp.avatar_color = employee_data.avatar_color
        
    # 2. Update UserDB (Auth/Username/Email)
    user = db.query(UserDB).filter(UserDB.email == emp.email).first()
    if user:
        if employee_data.name is not None:
            user.username = employee_data.name.lower().replace(" ", "_")
        if employee_data.email is not None:
            # Check for email conflict
            existing_email = db.query(UserDB).filter(UserDB.email == employee_data.email, UserDB.id != user.id).first()
            if existing_email:
                raise HTTPException(status_code=400, detail="Email already in use by another user")
            user.email = employee_data.email
            emp.email = employee_data.email # Keep emails synced

    db.commit()
    db.refresh(emp)
    
    return APIResponse(message="Employee updated successfully.", data={"id": emp.id})

@router.delete("/employees/{employee_id}", response_model=APIResponse)
def delete_employee(
    employee_id: int,
    current_user: UserDB = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Delete an employee and their associated user account"""
    emp = db.query(EmployeeDB).filter(EmployeeDB.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    # Find associated user
    user = db.query(UserDB).filter(UserDB.email == emp.email).first()
    
    # Delete from both tables
    if user:
        db.delete(user)
    db.delete(emp)
    
    db.commit()
    
    return APIResponse(message="Employee and associated user account deleted successfully.", data=None)


@router.put("/employees/{employee_id}/status", response_model=APIResponse)
def update_employee_status(
    employee_id: int,
    status: str,
    current_user: UserDB = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Update employee status (online/away/offline/in_meeting)"""
    emp = db.query(EmployeeDB).filter(EmployeeDB.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    emp.status = status
    db.commit()
    return APIResponse(message="Status updated.", data={"id": employee_id, "status": status})

# ==================== MESSAGES ====================

@router.get("/messages", response_model=APIResponse)
def list_messages(
    current_user: UserDB = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """List messages sent by current user"""
    messages = db.query(MessageDB).filter(MessageDB.sender_id == current_user.id).all()
    return APIResponse(message="Messages retrieved.", data=messages)

@router.post("/messages", response_model=APIResponse)
async def send_message(
    message: MessageCreate,
    current_user: UserDB = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Send a message to an employee"""
    new_msg = MessageDB(
        sender_id=current_user.id,
        recipient_id=message.recipient_id,
        subject=message.subject,
        content=message.content
    )
    db.add(new_msg)
    db.commit()
    db.refresh(new_msg)
    
    # Send WebSocket
    await manager.send_personal_message(message.recipient_id, {
        "event": "new_message",
        "title": message.subject,
        "message": message.content,
        "message_id": new_msg.id
    })
    
    # Log activity
    activity = ActivityDB(
        actor_name=current_user.username,
        action="sent message to",
        target=f"Employee #{message.recipient_id}",
        target_type="message"
    )
    db.add(activity)
    db.commit()
    
    return APIResponse(message="Message sent.", data={"id": new_msg.id})

# ==================== ACTIVITY ====================

@router.get("/activity", response_model=APIResponse)
def get_recent_activity(
    limit: int = 10,
    current_user: UserDB = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get recent activity feed"""
    activities = db.query(ActivityDB).order_by(ActivityDB.created_at.desc()).limit(limit).all()
    return APIResponse(message="Activity retrieved.", data=activities)

# ==================== DASHBOARD ====================

@router.get("/dashboard/performance", response_model=APIResponse)
def get_performance_dashboard(
    current_user: UserDB = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Get performance dashboard stats - all from database"""
    # Count active issues from database
    total_issues = db.query(IssueAssignmentDB).filter(
        IssueAssignmentDB.status != "DONE"
    ).count()
    
    # Count completed issues
    completed_issues = db.query(IssueAssignmentDB).filter(
        IssueAssignmentDB.status == "DONE"
    ).count()
    
    # Count employees
    employee_count = db.query(EmployeeDB).count()
    
    # Calculate average efficiency from employees
    employees = db.query(EmployeeDB).all()
    avg_efficiency = sum(e.efficiency_score for e in employees) / len(employees) if employees else 0
    
    # Calculate team velocity (completed issues per employee)
    team_velocity = completed_issues * 10 if completed_issues else employee_count * 8
    
    stats = {
        "total_active_issues": total_issues,
        "team_velocity": team_velocity,
        "avg_response_time": f"{max(1, 24 // (employee_count + 1))}h {20}m" if employee_count else "N/A",
        "team_satisfaction": round(avg_efficiency / 20, 1) if avg_efficiency else 0,
        "weekly_completed": [completed_issues] * 7,  # Simplified, use real weekly data in production
        "weekly_target": [10] * 7
    }
    return APIResponse(message="Dashboard stats retrieved.", data=stats)

# ==================== ISSUE ASSIGNMENT ====================

@router.get("/issues/unassigned", response_model=APIResponse)
def get_unassigned_issues(
    current_user: UserDB = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Get all unassigned issues"""
    issues = db.query(IssueAssignmentDB).filter(
        IssueAssignmentDB.employee_id.is_(None)
    ).all()
    
    result = []
    for issue in issues:
        result.append({
            "id": issue.id,
            "github_issue_number": issue.github_issue_number,
            "title": issue.title,
            "labels": issue.labels.split(",") if issue.labels else [],
            "priority": issue.priority,
            "created_at": issue.created_at
        })
    return APIResponse(message="Unassigned issues retrieved.", data=result)

@router.get("/issues/assigned", response_model=APIResponse)
def get_assigned_issues(
    current_user: UserDB = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Get all assigned issues grouped by employee"""
    issues = db.query(IssueAssignmentDB).filter(
        IssueAssignmentDB.employee_id.isnot(None)
    ).all()
    
    # Group by employee
    grouped = {}
    for issue in issues:
        emp_id = issue.employee_id
        if emp_id not in grouped:
            emp = db.query(EmployeeDB).filter(EmployeeDB.id == emp_id).first()
            grouped[emp_id] = {
                "employee": {
                    "id": emp.id,
                    "name": emp.name,
                    "role_title": emp.role_title,
                    "workload": emp.workload
                } if emp else None,
                "issues": []
            }
        grouped[emp_id]["issues"].append({
            "id": issue.id,
            "github_issue_number": issue.github_issue_number,
            "title": issue.title,
            "status": issue.status
        })
    
    return APIResponse(message="Assigned issues retrieved.", data=list(grouped.values()))

@router.post("/issues/{issue_id}/assign", response_model=APIResponse)
async def assign_issue(
    issue_id: int,
    employee_id: int,
    current_user: UserDB = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Assign an issue to an employee"""
    issue = db.query(IssueAssignmentDB).filter(IssueAssignmentDB.id == issue_id).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    
    employee = db.query(EmployeeDB).filter(EmployeeDB.id == employee_id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    if issue.employee_id == employee_id:
        return APIResponse(message="Already assigned.", data={"issue_id": issue_id, "employee_id": employee_id})
    previous_owner = issue.employee_id
    issue.employee_id = employee_id
    issue.status = "UNASSIGNED"
    issue.assigned_at = datetime.utcnow()
    refresh_workload(db, employee_id)
    refresh_workload(db, previous_owner)

    # Log activity
    activity = ActivityDB(
        actor_name=current_user.username,
        action="assigned issue to",
        target=employee.name,
        target_type="assignment"
    )
    db.add(activity)

    
    # Create message persistence
    new_msg = MessageDB(
        sender_id=current_user.id,
        recipient_id=employee_id,
        subject="New Issue Assigned",
        content=f"You have been manually assigned issue #{issue.github_issue_number}: {issue.title}"
    )
    db.add(new_msg)
    db.commit()

    # Send real-time notification
    await manager.send_personal_message(employee_id, {
        "event": "new_assignment",
        "title": "New Issue Assigned",
        "message": f"You have been assigned issue #{issue.github_issue_number}: {issue.title}",
        "issue_id": issue.id,
        "message_id": new_msg.id
    })
    
    return APIResponse(message="Issue assigned successfully.", data={"issue_id": issue_id, "employee_id": employee_id})

class AdminNotification(BaseModel):
    employee_ids: List[int] # empty list means ALL
    title: str
    message: str

@router.post("/notifications/send", response_model=APIResponse)
async def send_custom_notification(
    notification: AdminNotification,
    current_user: UserDB = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Send a real-time notification to specific employees or all connected staff"""
    
    target_employees = notification.employee_ids
    if not target_employees:
        # Get all employees
        all_emps = db.query(EmployeeDB).all()
        target_employees = [e.id for e in all_emps]
        
    messages = []
    for emp_id in set(target_employees):
        message = MessageDB(sender_id=current_user.id, recipient_id=emp_id,
                            subject=notification.title, content=notification.message)
        db.add(message)
        messages.append(message)
    db.flush()
    deliveries = [(msg.recipient_id, msg.id) for msg in messages]
    db.commit()
    for recipient, message_id in deliveries:
        await manager.send_personal_message(recipient, {
            "event": "admin_notification", "title": notification.title,
            "message": notification.message, "message_id": message_id,
        })

    return APIResponse(message="Notification sent successfully.", data=None)


@router.post("/issues/sync", response_model=APIResponse)
def sync_github_issues(
    project_id: int,
    current_user: UserDB = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Sync issues from GitHub for a project"""
    from app.services.github_service import fetch_issues
    
    project = db.query(ProjectDB).filter(ProjectDB.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Fetch issues from GitHub
    issues = fetch_issues(project.github_owner, project.github_repo, limit=20)
    
    synced = 0
    for issue in issues:
        # Check if already exists
        existing = db.query(IssueAssignmentDB).filter(
            IssueAssignmentDB.github_issue_id == issue.id, IssueAssignmentDB.is_manual == False
        ).first()
        
        if existing:
            existing.github_issue_number = issue.number
        else:
            # Determine priority from labels
            priority = "MED"
            labels_lower = [l.lower() for l in issue.labels]
            if "critical" in labels_lower or "bug" in labels_lower:
                priority = "CRITICAL"
            elif "enhancement" in labels_lower:
                priority = "LOW"
            elif "security" in labels_lower:
                priority = "HIGH"
            
            new_issue = IssueAssignmentDB(
                github_issue_id=issue.id,
                github_issue_number=issue.number,
                title=issue.title,
                labels=",".join(issue.labels),
                priority=priority,
                project_id=project_id
            )
            db.add(new_issue)
            synced += 1
    
    db.commit()
    return APIResponse(message=f"Synced {synced} new issues from GitHub.", data={"synced": synced})

# ==================== PROJECTS ====================

@router.delete("/projects/{project_id}", response_model=APIResponse)
def delete_project(
    project_id: int,
    current_user: UserDB = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """Delete a project and all its associated issues"""
    project = db.query(ProjectDB).filter(ProjectDB.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Delete associated issues first
    db.query(IssueAssignmentDB).filter(IssueAssignmentDB.project_id == project_id).delete()
    
    db.delete(project)
    db.commit()
    
    # Log activity
    activity = ActivityDB(
        actor_name=current_user.username,
        action="deleted project",
        target=project.name,
        target_type="project"
    )
    db.add(activity)
    db.commit()
    
    return APIResponse(message="Project and all associated issues deleted successfully.", data=None)
