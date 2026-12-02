from sqlalchemy import Boolean, Column, Integer, String, Enum, DateTime, Float, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.database import Base

class UserRole(str, enum.Enum):
    EMPLOYEE = "employee"
    ADMIN = "admin"

class EmployeeStatus(str, enum.Enum):
    ONLINE = "online"
    AWAY = "away"
    OFFLINE = "offline"
    IN_MEETING = "in_meeting"

class UserDB(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    disabled = Column(Boolean, default=False)
    role = Column(String, default=UserRole.EMPLOYEE)
    # Notification settings
    email_notifications = Column(Boolean, default=True)
    task_notifications = Column(Boolean, default=True)
    team_notifications = Column(Boolean, default=True)

class ProjectDB(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    description = Column(String, nullable=True)
    github_owner = Column(String)
    github_repo = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String, default="ON TRACK")
    deadline = Column(DateTime, nullable=True)
    progress = Column(Integer, default=0)

class EmployeeDB(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    email = Column(String, unique=True, index=True)
    role_title = Column(String)  # e.g. "Senior Dev", "Product Manager"
    department = Column(String)  # e.g. "Engineering", "Product"
    status = Column(String, default=EmployeeStatus.OFFLINE)
    efficiency_score = Column(Float, default=0.0)
    workload = Column(Integer, default=0)  # 0-100 percentage
    specializations = Column(String)  # comma-separated
    avatar_color = Column(String, default="#4F46E5")  # for UI initials
    created_at = Column(DateTime, default=datetime.utcnow)

class MessageDB(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(Integer, ForeignKey("users.id"))
    recipient_id = Column(Integer, ForeignKey("employees.id"))
    subject = Column(String)
    content = Column(Text)
    read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class ActivityDB(Base):
    __tablename__ = "activities"

    id = Column(Integer, primary_key=True, index=True)
    actor_name = Column(String)  # e.g. "Sarah Jenkins"
    action = Column(String)  # e.g. "completed task"
    target = Column(String)  # e.g. "API-902"
    target_type = Column(String)  # e.g. "task", "profile", "comment"
    created_at = Column(DateTime, default=datetime.utcnow)

class IssueAssignmentDB(Base):
    __tablename__ = "issue_assignments"

    id = Column(Integer, primary_key=True, index=True)
    github_issue_id = Column(Integer)
    github_issue_number = Column(Integer)
    title = Column(String)
    labels = Column(String)  # comma-separated
    priority = Column(String)  # CRITICAL, HIGH, MED, LOW
    status = Column(String, default="UNASSIGNED")  # UNASSIGNED, IN_PROGRESS, REVIEW, DONE
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    parent_issue_id = Column(Integer, nullable=True) # If this is a manual task for a specific triaged issue
    is_manual = Column(Boolean, default=False)
    assigned_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
