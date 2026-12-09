from app.models_db import EmployeeDB, IssueAssignmentDB


def refresh_workload(db, employee_id):
    if employee_id is None:
        return
    db.flush()
    employee = db.get(EmployeeDB, employee_id)
    count = db.query(IssueAssignmentDB).filter(
        IssueAssignmentDB.employee_id == employee_id,
        IssueAssignmentDB.status != "DONE",
    ).count()
    if employee:
        employee.workload = min(100, count * 25)
