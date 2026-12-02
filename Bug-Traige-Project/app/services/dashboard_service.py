from typing import List, Dict, Any
from sqlalchemy.orm import Session
from app.models_db import ProjectDB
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
        "code_review": 3, # Mock
        "efficiency": "94%" # Mock
    }

def get_sprint_board(db: Session, project_id: int = None, token: str = None) -> Dict[str, List[Any]]:
    if project_id:
        projects = db.query(ProjectDB).filter(ProjectDB.id == project_id).all()
    else:
        projects = db.query(ProjectDB).all()
        
    sprint_board = {
        "todo": [],
        "doing": [],
        "done": []
    }
    
    for project in projects:
        try:
            issues = fetch_issues(project.github_owner, project.github_repo, token, limit=50)
            for issue in issues:
                # Enhanced mapping logic
                labels = [l.lower() for l in issue.labels]
                
                # 1. Done
                if "done" in labels or "closed" in labels: 
                    sprint_board["done"].append(issue)
                # 2. Doing (only explicit 'doing' / 'in progress' label — assignee alone is NOT enough)
                elif "doing" in labels or "in progress" in labels:
                    sprint_board["doing"].append(issue)
                # 3. ToDo (Rest)
                else:
                    sprint_board["todo"].append(issue)
                    
        except Exception:
            continue
            
    return sprint_board
