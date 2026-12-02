from fastapi import APIRouter, HTTPException, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.database import get_db
from app.auth import get_current_active_user
from app.models_db import (
    UserDB, EmployeeDB, IssueAssignmentDB, ProjectDB, ActivityDB, MessageDB
)
from app.models import APIResponse
from app.services.notification_service import manager
from app.services.github_service import get_github_issue_status

router = APIRouter(tags=["Employee Portal"])

def get_current_employee(current_user: UserDB = Depends(get_current_active_user), db: Session = Depends(get_db)) -> EmployeeDB:
    """Helper to get the EmployeeDB record associated with the current UserDB (matched by email)"""
    employee = db.query(EmployeeDB).filter(EmployeeDB.email == current_user.email).first()
    if not employee:
         raise HTTPException(status_code=403, detail="Current logged in user is not registered as an Employee. Contact Admin.")
    return employee


# ==================== WEBSOCKETS ====================

@router.websocket("/ws/notifications/{employee_id}")
async def websocket_endpoint(websocket: WebSocket, employee_id: int):
    """
    Real-time notification WebSocket.
    Clients connect here with their employee_id.
    """
    await manager.connect(employee_id, websocket)
    try:
        while True:
            # We just keep the connection alive. 
            # If the client sends something, we can acknowledge or just log it.
            data = await websocket.receive_text()
            # For this app, we don't necessarily need the client to send messages here,
            # this is primarily for pushing server-to-client notifications.
    except WebSocketDisconnect:
        manager.disconnect(employee_id, websocket)


# ==================== EMPLOYEE TASKS ====================

@router.get("/employee/tasks", response_model=APIResponse)
def get_my_tasks(
    type: Optional[str] = None, # 'issue' or 'task'
    current_employee: EmployeeDB = Depends(get_current_employee),
    db: Session = Depends(get_db)
):
    """List tasks assigned to the current employee, grouped by project. Optionally syncs with GitHub."""
    query = db.query(IssueAssignmentDB).filter(
        IssueAssignmentDB.employee_id == current_employee.id
    )
    
    if type == 'issue':
        query = query.filter(IssueAssignmentDB.is_manual == False)
    elif type == 'task':
        query = query.filter(IssueAssignmentDB.is_manual == True)
        
    issues = query.all()
    
    # Sync with GitHub if it's an issue and not DONE
    for issue in issues:
        if not issue.is_manual and issue.status != "DONE":
            project = db.query(ProjectDB).filter(ProjectDB.id == issue.project_id).first()
            if project:
                try:
                    gh_status = get_github_issue_status(
                        project.github_owner, 
                        project.github_repo, 
                        issue.github_issue_number
                    )
                    if gh_status == 'closed':
                        issue.status = "DONE"
                        
                        # Update workload
                        assigned_count = db.query(IssueAssignmentDB).filter(
                            IssueAssignmentDB.employee_id == current_employee.id,
                            IssueAssignmentDB.status != "DONE"
                        ).count()
                        current_employee.workload = max(0, min(100, (assigned_count) * 25))
                        db.commit()
                except:
                    continue # Skip if sync fails
    
    # Group by project
    grouped = {}
    for issue in issues:
        proj_id = issue.project_id
        if proj_id not in grouped:
            project = db.query(ProjectDB).filter(ProjectDB.id == proj_id).first()
            if not project:
                continue
            grouped[proj_id] = {
                "project_id": project.id,
                "project_name": project.name,
                "tasks": []
            }
        
        grouped[proj_id]["tasks"].append({
            "id": issue.id,
            "github_issue_number": issue.github_issue_number,
            "title": issue.title,
            "priority": issue.priority,
            "status": issue.status,
            "labels": issue.labels.split(",") if issue.labels else [],
            "assigned_at": issue.assigned_at,
            "is_manual": issue.is_manual,
            "parent_issue_id": issue.parent_issue_id
        })

    return APIResponse(message="Assigned items retrieved.", data=list(grouped.values()))

from pydantic import BaseModel
class TaskStatusUpdate(BaseModel):
    status: str # e.g., IN_PROGRESS, REVIEW, DONE

class TaskCreate(BaseModel):
    title: str
    priority: str
    project_id: Optional[int] = None
    labels: Optional[List[str]] = []
    parent_issue_id: Optional[int] = None # Linking the task to a specific bug

@router.post("/employee/tasks", response_model=APIResponse)
async def create_employee_task(
    task_data: TaskCreate,
    current_employee: EmployeeDB = Depends(get_current_employee),
    db: Session = Depends(get_db)
):
    """Create a new task and assign it to the current employee"""
    
    # If project_id not provided, pick the first project
    project_id = task_data.project_id
    if not project_id:
        project = db.query(ProjectDB).first()
        if not project:
            raise HTTPException(status_code=400, detail="No projects available to link the task to.")
        project_id = project.id

    # Create dummy GitHub IDs for manual tasks
    import random
    dummy_id = random.randint(100000, 999999)

    new_task = IssueAssignmentDB(
        github_issue_id=dummy_id,
        github_issue_number=dummy_id,
        title=task_data.title,
        priority=task_data.priority,
        labels=",".join(task_data.labels) if task_data.labels else "",
        status="UNASSIGNED",
        project_id=project_id,
        employee_id=current_employee.id,
        is_manual=True,
        parent_issue_id=task_data.parent_issue_id,
        assigned_at=datetime.utcnow()
    )
    
    # Update status to To Do equivalent in DB (which is often UNASSIGNED but assigned to employee)
    # Actually, in the frontend, UNASSIGNED mapped to "To Do". 
    # And if assigned to employee, it shows on their board.
    
    db.add(new_task)
    
    # Update workload
    assigned_count = db.query(IssueAssignmentDB).filter(
        IssueAssignmentDB.employee_id == current_employee.id,
        IssueAssignmentDB.status != "DONE"
    ).count()
    current_employee.workload = min(100, (assigned_count + 1) * 25)
    
    db.commit()
    db.refresh(new_task)

    # Log activity
    activity = ActivityDB(
        actor_name=current_employee.name,
        action="manually created a task",
        target=f"Task: {new_task.title}",
        target_type="task"
    )
    db.add(activity)
    db.commit()

    return APIResponse(message="Task created successfully.", data={"id": new_task.id, "title": new_task.title})

@router.put("/employee/tasks/{issue_id}/status", response_model=APIResponse)
async def update_task_status(
    issue_id: int,
    status_update: TaskStatusUpdate,
    current_employee: EmployeeDB = Depends(get_current_employee),
    current_user: UserDB = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update the status of a specific task and notify admin implicitly via activity log"""
    valid_statuses = ["UNASSIGNED", "IN_PROGRESS", "REVIEW", "DONE"]
    if status_update.status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of {valid_statuses}")

    issue = db.query(IssueAssignmentDB).filter(
        IssueAssignmentDB.id == issue_id,
        IssueAssignmentDB.employee_id == current_employee.id
    ).first()

    if not issue:
        raise HTTPException(status_code=404, detail="Task not found or not assigned to you.")

    issue.status = status_update.status
    
    # Recalculate workload if task is marked DONE
    if status_update.status == "DONE":
        assigned_count = db.query(IssueAssignmentDB).filter(
            IssueAssignmentDB.employee_id == current_employee.id,
            IssueAssignmentDB.status != "DONE"
        ).count()
        # the count includes the current issue still since we haven't committed
        # wait, we just set issue.status to DONE above. The query sees uncommitted state only if flush happens.
        # Let's just calculate manually:
        current_employee.workload = max(0, min(100, (assigned_count - 1 if assigned_count > 0 else 0) * 25))

    db.commit()

    # Log activity for admin dashboard
    activity = ActivityDB(
        actor_name=current_employee.name,
        action=f"updated task status to {status_update.status}",
        target=f"Issue #{issue.github_issue_number} ({issue.title})",
        target_type="task"
    )
    db.add(activity)
    db.commit()

    return APIResponse(message="Task status updated successfully.", data={"issue_id": issue.id, "status": issue.status})

# ==================== NOTIFICATIONS ====================

@router.get("/employee/notifications", response_model=APIResponse)
def get_my_notifications(
    limit: int = 20,
    current_employee: EmployeeDB = Depends(get_current_employee),
    db: Session = Depends(get_db)
):
    """Retrieve personal notifications/messages from admin"""
    messages = db.query(MessageDB).filter(
        MessageDB.recipient_id == current_employee.id
    ).order_by(MessageDB.created_at.desc()).limit(limit).all()

    result = []
    for msg in messages:
        # Also let's try to fetch sender name if possible
        sender = db.query(UserDB).filter(UserDB.id == msg.sender_id).first()
        result.append({
            "id": msg.id,
            "sender_name": sender.username if sender else "Admin",
            "subject": msg.subject,
            "content": msg.content,
            "read": msg.read,
            "created_at": msg.created_at
        })

    return APIResponse(message="Notifications retrieved successfully.", data=result)

@router.put("/employee/notifications/{message_id}/read", response_model=APIResponse)
def mark_notification_read(
    message_id: int,
    current_employee: EmployeeDB = Depends(get_current_employee),
    db: Session = Depends(get_db)
):
    """Mark a specific notification as read"""
    msg = db.query(MessageDB).filter(
        MessageDB.id == message_id,
        MessageDB.recipient_id == current_employee.id
    ).first()

    if not msg:
        raise HTTPException(status_code=404, detail="Notification not found.")

    msg.read = True
    db.commit()

    return APIResponse(message="Notification marked as read.", data={"id": msg.id, "read": msg.read})

