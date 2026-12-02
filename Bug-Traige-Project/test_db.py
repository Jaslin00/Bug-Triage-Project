import sqlite3

def test_db():
    conn = sqlite3.connect('sql_app.db')
    cursor = conn.cursor()
    
    with open('db_out.txt', 'w') as f:
        f.write("--- USERS (UserDB) ---\n")
        cursor.execute("SELECT id, username, email, role FROM users")
        for row in cursor.fetchall():
            f.write(f"{row}\n")
            
        f.write("\n--- EMPLOYEES (EmployeeDB) ---\n")
        cursor.execute("SELECT id, name, email FROM employees")
        for row in cursor.fetchall():
            f.write(f"{row}\n")
        
    conn.close()

if __name__ == "__main__":
    test_db()
