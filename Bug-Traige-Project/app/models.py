from enum import Enum
from typing import List, Optional
from pydantic import BaseModel

class Severity(str, Enum):
    TRIVIAL = "trivial"
    MINOR = "minor"
    MAJOR = "major"
    CRITICAL = "critical"

class ExperienceLevel(str, Enum):
    TRAINEE = "trainee"
    JUNIOR = "junior"
    SENIOR = "senior"

class Employee(BaseModel):
    active_tasks: int = 0
    id: str
    name: str
    experience_level: ExperienceLevel
    specializations: List[str]

class Issue(BaseModel):
    number: int
    id: int
    title: str
    body: Optional[str] = None
    url: str
    labels: List[str] = []
    severity: Optional[Severity] = None
    assignee: Optional[str] = None

class Assignment(BaseModel):
    issue: Issue
    assigned_to: Optional[Employee] = None
    reason: str

class ErrorDetail(BaseModel):
    code: int
    type: str
    description: str

class APIResponse(BaseModel):
    message: str
    data: Optional[object] = None
    error: Optional[ErrorDetail] = None

# Auth Models
class User(BaseModel):
    username: str
    email: Optional[str] = None
    disabled: Optional[bool] = None

class UserInDB(User):
    hashed_password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    role: str

class TokenData(BaseModel):
    username: Optional[str] = None

from datetime import datetime

class Project(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    github_owner: str
    github_repo: str
    created_at: Optional[datetime] = None
    status: str
    deadline: Optional[datetime] = None
    progress: int

    class Config:
        from_attributes = True

# --- Admin Portal Models ---

class EmployeeResponse(BaseModel):
    id: int
    name: str
    email: str
    role_title: str
    department: str
    status: str
    efficiency_score: float
    workload: int
    specializations: List[str]
    avatar_color: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class EmployeeCreate(BaseModel):
    name: str
    email: str
    password: Optional[str] = None
    role_title: str
    department: str
    specializations: List[str]
    avatar_color: Optional[str] = "#4F46E5"

class EmployeeUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    role_title: Optional[str] = None
    department: Optional[str] = None
    specializations: Optional[List[str]] = None
    avatar_color: Optional[str] = None

class MessageCreate(BaseModel):
    recipient_id: int
    subject: str
    content: str

class MessageResponse(BaseModel):
    id: int
    sender_id: int
    recipient_id: int
    subject: str
    content: str
    read: bool
    created_at: datetime

    class Config:
        from_attributes = True

class ActivityResponse(BaseModel):
    id: int
    actor_name: str
    action: str
    target: str
    target_type: str
    created_at: datetime

    class Config:
        from_attributes = True

class UserSettings(BaseModel):
    email_notifications: bool
    task_notifications: bool
    team_notifications: bool

class PasswordUpdate(BaseModel):
    current_password: str
    new_password: str

class DashboardStats(BaseModel):
    total_active_issues: int
    team_velocity: int
    avg_response_time: str
    team_satisfaction: float
    weekly_completed: List[int]
    weekly_target: List[int]

class IssueAssignmentCreate(BaseModel):
    github_issue_id: int
    github_issue_number: int
    title: str
    labels: List[str]
    priority: str
    project_id: int

class IssueAssignmentResponse(BaseModel):
    id: int
    github_issue_id: int
    github_issue_number: int
    title: str
    labels: List[str]
    priority: str
    status: str
    employee_id: Optional[int] = None
    project_id: int
    assigned_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True
