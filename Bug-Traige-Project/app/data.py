from app.models import Employee, ExperienceLevel

EMPLOYEES = [
    Employee(
        id="E001",
        name="Alice Smith",
        experience_level=ExperienceLevel.SENIOR,
        specializations=["Python", "AI", "FastAPI"]
    ),
    Employee(
        id="E002",
        name="Bob Jones",
        experience_level=ExperienceLevel.JUNIOR,
        specializations=["React Native", "JavaScript"]
    ),
    Employee(
        id="E003",
        name="Charlie Brown",
        experience_level=ExperienceLevel.TRAINEE,
        specializations=["HTML", "CSS", "Basic Python"]
    ),
    Employee(
        id="E004",
        name="Diana Prince",
        experience_level=ExperienceLevel.SENIOR,
        specializations=["Next.js", "React", "Node.js"]
    ),
    Employee(
        id="E005",
        name="Evan Wright",
        experience_level=ExperienceLevel.JUNIOR,
        specializations=["Flutter", "Dart"]
    )
]

# Password is "admin"
# Generated with passlib.context.CryptContext(schemes=["bcrypt"]).hash("admin")
USERS_DB = {
    "admin": {
        "username": "admin",
        "email": "admin@example.com",
        "hashed_password": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxw96pPr5W/6e.yje3.f01YidRE4g",
        "disabled": False,
    }
}
