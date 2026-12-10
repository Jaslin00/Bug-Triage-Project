from fastapi import HTTPException
import requests
from typing import List, Optional
from app.models import Issue

GITHUB_API_URL = "https://api.github.com"

def fetch_issues(owner: str, repo: str, token: Optional[str] = None, limit: int = 5) -> List[Issue]:
    url = f"{GITHUB_API_URL}/repos/{owner}/{repo}/issues"
    headers = {}
    if token:
        headers["Authorization"] = f"token {token}"
    
    # Add per_page to GitHub API request to fetch more if needed, but we will slice the result
    params = {"per_page": 100, "state": "open"}
    
    response = requests.get(url, headers=headers, params=params, timeout=10)
    
    if response.status_code != 200:
        detail = f"GitHub API error: {response.status_code}"
        if response.status_code == 404:
            detail = f"Repository '{owner}/{repo}' not found on GitHub."
        elif response.status_code == 401:
            detail = "Invalid GitHub token provided."
            
        raise HTTPException(status_code=response.status_code if response.status_code in [401, 403, 404] else 502, detail=detail)
    
    data = response.json()
    print(f"Fetched {len(data)} items from GitHub")
    issues = []
    for item in data:
        # Skip pull requests
        if "pull_request" in item:
            continue
            
        issues.append(Issue(
            id=item["id"],
            number=item["number"],
            title=item["title"],
            body=item.get("body", ""),
            url=item["html_url"],
            labels=[label["name"] for label in item.get("labels", [])],
            assignee=item.get("assignee", {}).get("login") if item.get("assignee") else None
        ))
        
        if len(issues) >= limit:
            break
            
    print(f"Returning {len(issues)} issues after filtering PRs (Limit: {limit})")
    return issues

def fetch_pull_requests(owner: str, repo: str, token: Optional[str] = None, limit: int = 10):
    url = f"{GITHUB_API_URL}/repos/{owner}/{repo}/pulls"
    headers = {}
    if token:
        headers["Authorization"] = f"token {token}"
    
    params = {"state": "open", "per_page": limit}
    response = requests.get(url, headers=headers, params=params, timeout=10)
    
    if response.status_code != 200:
        raise HTTPException(status_code=response.status_code if response.status_code in [401, 403, 404] else 502, detail=f"GitHub PR fetch error: {response.status_code}")
    
    return response.json()

def fetch_repo_details(owner: str, repo: str, token: Optional[str] = None):
    url = f"{GITHUB_API_URL}/repos/{owner}/{repo}"
    headers = {}
    if token:
        headers["Authorization"] = f"token {token}"
    
    response = requests.get(url, headers=headers, timeout=10)
    
    if response.status_code != 200:
        raise HTTPException(status_code=response.status_code if response.status_code in [401, 403, 404] else 502, detail=f"GitHub Repo details fetch error: {response.status_code}")
    
    return response.json()

def get_github_issue_status(owner: str, repo: str, issue_number: int, token: Optional[str] = None) -> str:
    """Fetch the current status of a specific GitHub issue"""
    url = f"{GITHUB_API_URL}/repos/{owner}/{repo}/issues/{issue_number}"
    headers = {}
    if token:
        headers["Authorization"] = f"token {token}"
    
    response = requests.get(url, headers=headers, timeout=10)
    if response.status_code != 200:
        return "unknown"
    
    data = response.json()
    return data.get("state", "unknown") # Returns 'open' or 'closed'
