import os
import logging

# Force PyTorch and disable TensorFlow to avoid conflicts
os.environ["USE_TORCH"] = "1"
os.environ["USE_TF"] = "0"
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"

from typing import List, Optional
from app.models import Issue, Employee, Assignment, Severity, ExperienceLevel
from app.data import EMPLOYEES
from functools import lru_cache

# Setup logging
logger = logging.getLogger("uvicorn")

# Initialize the Zero-Shot Classification pipeline
# We use a smaller model 'typeform/distilbert-base-uncased-mnli' for faster CPU inference.
model_name = "typeform/distilbert-base-uncased-mnli"
cache_dir = os.path.join(os.getcwd(), "ml_models")

logger.info(f"Configured ML model: {model_name}")
logger.info(f"Model will be saved/loaded from: {cache_dir}")

@lru_cache(maxsize=1)
def get_classifier():
    from transformers import pipeline
    return pipeline("zero-shot-classification", model=model_name,
                    model_kwargs={"cache_dir": cache_dir})


def classify_severity(issue: Issue) -> Severity:
    text = f"{issue.title} {issue.body or ''}"
    candidate_labels = ["critical", "major", "minor", "trivial"]
    
    # The model predicts which label best fits the text
    result = get_classifier()(text, candidate_labels)
    top_label = result['labels'][0]
    
    return Severity(top_label)

def assign_issue(issue: Issue) -> Assignment:
    if not issue.severity:
        issue.severity = classify_severity(issue)
    
    # 1. Filter by Experience Level based on Severity
    required_levels = []
    if issue.severity == Severity.CRITICAL:
        required_levels = [ExperienceLevel.SENIOR]
    elif issue.severity == Severity.MAJOR:
        required_levels = [ExperienceLevel.SENIOR, ExperienceLevel.JUNIOR]
    elif issue.severity == Severity.MINOR:
        required_levels = [ExperienceLevel.JUNIOR, ExperienceLevel.TRAINEE]
    elif issue.severity == Severity.TRIVIAL:
        required_levels = [ExperienceLevel.TRAINEE]
    
    candidates = [e for e in EMPLOYEES if e.experience_level in required_levels]
    if not candidates:
        candidates = EMPLOYEES

    # 2. Use ML to find the best specialization match
    # We treat employee specializations as "labels" and see which one fits the issue text best.
    
    text = f"{issue.title} {issue.body or ''}"
    
    # Collect all unique specializations from candidates
    all_specs = set()
    for emp in candidates:
        all_specs.update(emp.specializations)
    
    candidate_labels = list(all_specs)
    
    if not candidate_labels:
         # Fallback if no specs found
        return Assignment(issue=issue, assigned_to=candidates[0], reason="No specialization available; selected first eligible employee")

    # Run classification
    result = get_classifier()(text, candidate_labels)
    best_spec = result['labels'][0]
    confidence = result['scores'][0]
    
    # Find the employee who has this best_spec
    # If multiple have it, we could pick the one with higher experience or just the first one.
    best_candidate = next((e for e in candidates if best_spec in e.specializations), candidates[0])
    
    return Assignment(
        issue=issue,
        assigned_to=best_candidate,
        reason=f"Severity: {issue.severity} (ML), Best Skill Match: {best_spec} ({confidence:.2f})"
    )

def triage_issues(issues: List[Issue]) -> List[Assignment]:
    """Legacy function using hardcoded employees - deprecated"""
    assignments = []
    for issue in issues:
        assignments.append(assign_issue(issue))
    return assignments

def assign_issue_with_employees(issue: Issue, employees: List[Employee]) -> Assignment:
    """Assign issue using provided employee list from database"""
    if not issue.severity:
        issue.severity = classify_severity(issue)
    
    # 1. Filter by Experience Level based on Severity
    required_levels = []
    if issue.severity == Severity.CRITICAL:
        required_levels = [ExperienceLevel.SENIOR]
    elif issue.severity == Severity.MAJOR:
        required_levels = [ExperienceLevel.SENIOR, ExperienceLevel.JUNIOR]
    elif issue.severity == Severity.MINOR:
        required_levels = [ExperienceLevel.JUNIOR, ExperienceLevel.TRAINEE]
    elif issue.severity == Severity.TRIVIAL:
        required_levels = [ExperienceLevel.TRAINEE]
    
    candidates = [e for e in employees if e.experience_level in required_levels] or list(employees)
    candidates.sort(key=lambda employee: (employee.active_tasks, employee.id))

    # 2. Use ML to find the best specialization match
    text = f"{issue.title} {issue.body or ''}"
    
    # Collect all unique specializations from candidates
    all_specs = set()
    for emp in candidates:
        all_specs.update(emp.specializations)
    
    candidate_labels = list(all_specs)
    
    if not candidate_labels:
        # Fallback if no specs found
        return Assignment(issue=issue, assigned_to=candidates[0] if candidates else None, reason="No specialization available; selected first eligible employee")

    # Run classification
    result = get_classifier()(text, candidate_labels)
    best_spec = result['labels'][0]
    confidence = result['scores'][0]
    
    # Find the employee who has this best_spec
    best_candidate = next((e for e in candidates if best_spec in e.specializations), candidates[0] if candidates else None)
    
    return Assignment(
        issue=issue,
        assigned_to=best_candidate,
        reason=f"Severity: {issue.severity} (ML), Best Skill Match: {best_spec} ({confidence:.2f})"
    )

def triage_issues_with_employees(issues: List[Issue], employees: List[Employee]) -> List[Assignment]:
    """Triage issues using employees from database"""
    assignments = []
    for issue in issues:
        assignment = assign_issue_with_employees(issue, employees)
        assignments.append(assignment)
        if assignment.assigned_to:
            for employee in employees:
                if employee.id == assignment.assigned_to.id:
                    employee.active_tasks += 1
                    break
    return assignments
