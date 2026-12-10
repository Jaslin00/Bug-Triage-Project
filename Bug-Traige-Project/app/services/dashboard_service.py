from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models_db import ProjectDB, IssueAssignmentDB, EmployeeDB
from app.services.github_service import fetch_issues, fetch_pull_requests

def get_dashboard_stats(db: Session, token: str = None) -> Dict[str, Any]:
    projects = db.query(ProjectDB).all()
    
    total_issues = 0
    total_prs = 0
    
    # In a real app, do this asynchronously
    for project in projects:
        try:
            issues = fetch_issues(project.github_owner, project.github_repo, token, limit=100)
            total_issues += len(issues)
            
            prs = fetch_pull_requests(project.github_owner, project.github_repo, token, limit=100)
            total_prs += len(prs)
        except Exception as e:
            print(f"Error fetching stats for {project.name}: {e}")
            continue
            
    return {
        "open_issues": total_issues,
        "pull_requests": total_prs,
        "code_review": db.query(IssueAssignmentDB).filter_by(status="REVIEW").count(),
        "efficiency": f"{db.query(func.avg(EmployeeDB.efficiency_score)).scalar() or 0:.0f}%",
    }

def get_sprint_board(db: Session, project_id: int = None, token: str = None) -> Dict[str, List[Any]]:
    query = db.query(IssueAssignmentDB, ProjectDB).join(ProjectDB, ProjectDB.id == IssueAssignmentDB.project_id)
    if project_id is not None:
        query = query.filter(ProjectDB.id == project_id)
    board = {"todo": [], "doing": [], "review": [], "done": []}
    columns = {"IN_PROGRESS": "doing", "REVIEW": "review", "DONE": "done"}
    for issue, project in query.order_by(IssueAssignmentDB.id):
        url = None
        if not issue.is_manual and issue.github_issue_number != issue.github_issue_id:
            url = f"https://github.com/{project.github_owner}/{project.github_repo}/issues/{issue.github_issue_number}"
        board[columns.get(issue.status, "todo")].append({
            "id": issue.github_issue_id, "github_issue_number": issue.github_issue_number,
            "title": issue.title, "labels": issue.labels.split(",") if issue.labels else [],
            "priority": issue.priority, "status": issue.status, "url": url,
            "assignee": issue.employee_id, "created_at": issue.created_at,
        })
    return board
