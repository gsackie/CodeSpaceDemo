import os
import sqlite3
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


DB_FILENAME: str = "employees.db"


def get_db_path() -> str:
    return os.path.join(os.path.dirname(__file__), DB_FILENAME)


def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    path = db_path or get_db_path()
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def employees_columns(conn: sqlite3.Connection) -> List[str]:
    cur = conn.execute("PRAGMA table_info(employees)")
    cols = [row[1] for row in cur.fetchall()]
    return cols


def has_text_department(conn: sqlite3.Connection) -> bool:
    return "department" in employees_columns(conn)


def ensure_department(conn: sqlite3.Connection, department_name: str) -> int:
    conn.execute("CREATE TABLE IF NOT EXISTS departments (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE)")
    cur = conn.execute("SELECT id FROM departments WHERE name = ?", [department_name])
    row = cur.fetchone()
    if row:
        return int(row[0])
    cur = conn.execute("INSERT INTO departments (name) VALUES (?)", [department_name])
    conn.commit()
    return int(cur.lastrowid)


def create_employee(name: str, department: str, hire_date: str, salary: float) -> int:
    """Insert a new employee. Supports either a TEXT department column or a department_id with departments table."""
    with get_connection() as conn:
        if has_text_department(conn):
            cur = conn.execute(
                "INSERT INTO employees (name, department, hire_date, salary) VALUES (?, ?, ?, ?)",
                [name, department, hire_date, salary],
            )
            conn.commit()
            return int(cur.lastrowid)
        else:
            dept_id = ensure_department(conn, department)
            cur = conn.execute(
                "INSERT INTO employees (name, department_id, hire_date, salary) VALUES (?, ?, ?, ?)",
                [name, dept_id, hire_date, salary],
            )
            conn.commit()
            return int(cur.lastrowid)


def read_employees() -> List[Dict[str, Any]]:
    """Return a list of employees with department name if available."""
    with get_connection() as conn:
        if has_text_department(conn):
            cur = conn.execute(
                "SELECT id, name, department, hire_date, salary FROM employees ORDER BY id"
            )
        else:
            # Fall back to joining departments if only department_id exists
            cur = conn.execute(
                """
                SELECT e.id, e.name, d.name AS department, e.hire_date, e.salary
                FROM employees e
                LEFT JOIN departments d ON d.id = e.department_id
                ORDER BY e.id
                """
            )
        rows = cur.fetchall()
        return [dict(row) for row in rows]


def update_salary(employee_id: int, new_salary: float) -> int:
    with get_connection() as conn:
        cur = conn.execute("UPDATE employees SET salary = ? WHERE id = ?", [new_salary, employee_id])
        conn.commit()
        return cur.rowcount


def delete_employee(employee_id: int) -> int:
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM employees WHERE id = ?", [employee_id])
        conn.commit()
        return cur.rowcount


def display_employees(employees: List[Dict[str, Any]]) -> None:
    """Display employees in a formatted table."""
    if not employees:
        print("No employees found.")
        return
    
    print(f"{'ID':<3} {'Name':<20} {'Department':<12} {'Hire Date':<12} {'Salary':<10}")
    print("-" * 60)
    for emp in employees:
        salary_str = f"${emp['salary']:,.0f}" if emp['salary'] else "N/A"
        dept = emp.get('department', 'N/A')
        print(f"{emp['id']:<3} {emp['name']:<20} {dept:<12} {emp['hire_date']:<12} {salary_str:<10}")


def get_user_input(prompt: str, default: str = "") -> str:
    """Get user input with optional default value."""
    if default:
        response = input(f"{prompt} [{default}]: ").strip()
        return response if response else default
    return input(f"{prompt}: ").strip()


def menu_create_employee() -> None:
    """Interactive employee creation."""
    print("\n=== CREATE EMPLOYEE ===")
    name = get_user_input("Employee name")
    if not name:
        print("Name is required!")
        return
    
    department = get_user_input("Department")
    hire_date = get_user_input("Hire date (YYYY-MM-DD)", "2025-01-01")
    
    try:
        salary = float(get_user_input("Salary", "50000"))
    except ValueError:
        print("Invalid salary amount!")
        return
    
    try:
        emp_id = create_employee(name, department, hire_date, salary)
        print(f" Created employee with ID: {emp_id}")
    except Exception as e:
        print(f" Error creating employee: {e}")


def menu_read_employees() -> None:
    """Display all employees."""
    print("\n=== ALL EMPLOYEES ===")
    try:
        employees = read_employees()
        display_employees(employees)
        print(f"\nTotal employees: {len(employees)}")
    except Exception as e:
        print(f" Error reading employees: {e}")


def menu_update_salary() -> None:
    """Interactive salary update."""
    print("\n=== UPDATE SALARY ===")
    
    # Show current employees first
    employees = read_employees()
    if not employees:
        print("No employees found to update.")
        return
    
    display_employees(employees)
    
    try:
        emp_id = int(get_user_input("\nEmployee ID to update"))
    except ValueError:
        print("Invalid employee ID!")
        return
    
    try:
        new_salary = float(get_user_input("New salary"))
    except ValueError:
        print("Invalid salary amount!")
        return
    
    try:
        rows_updated = update_salary(emp_id, new_salary)
        if rows_updated > 0:
            print(f" Updated salary for employee ID {emp_id}")
        else:
            print(f" No employee found with ID {emp_id}")
    except Exception as e:
        print(f" Error updating salary: {e}")


def menu_delete_employee() -> None:
    """Interactive employee deletion."""
    print("\n=== DELETE EMPLOYEE ===")
    
    # Show current employees first
    employees = read_employees()
    if not employees:
        print("No employees found to delete.")
        return
    
    display_employees(employees)
    
    try:
        emp_id = int(get_user_input("\nEmployee ID to delete"))
    except ValueError:
        print("Invalid employee ID!")
        return
    
    # Confirm deletion
    confirm = get_user_input(f"Are you sure you want to delete employee ID {emp_id}? (yes/no)", "no").lower()
    if confirm not in ['yes', 'y']:
        print("Deletion cancelled.")
        return
    
    try:
        rows_deleted = delete_employee(emp_id)
        if rows_deleted > 0:
            print(f" Deleted employee ID {emp_id}")
        else:
            print(f" No employee found with ID {emp_id}")
    except Exception as e:
        print(f" Error deleting employee: {e}")


def run_demo() -> None:
    """Run the original demo functionality."""
    print("\n=== RUNNING DEMO ===")
    print("\n-- CREATE --")
    new_id = create_employee(
        name="Test User",
        department="Engineering",
        hire_date="2025-01-01",
        salary=70000.0,
    )
    print(f"Created employee with id={new_id}")

    print("\n-- READ --")
    for emp in read_employees():
        print(emp)

    print("\n-- UPDATE --")
    updated = update_salary(new_id, 75000.0)
    print(f"Rows updated: {updated}")

    print("\n-- READ (after update) --")
    for emp in read_employees():
        print(emp)

    print("\n-- DELETE --")
    deleted = delete_employee(new_id)
    print(f"Rows deleted: {deleted}")

    print("\n-- READ (after delete) --")
    for emp in read_employees():
        print(emp)


def show_menu() -> None:
    """Display the main menu."""
    print("\n" + "="*50)
    print("EMPLOYEE DATABASE MANAGEMENT SYSTEM")
    print("="*50)
    print("1. List all employees")
    print("2. Create new employee")
    print("3. Update employee salary")
    print("4. Delete employee")
    print("5. Run demo (create/read/update/delete test)")
    print("6. Exit")
    print("="*50)


def main() -> None:
    """Main application loop."""
    while True:
        show_menu()
        choice = get_user_input("\nSelect option (1-6)", "1")
        
        if choice == "1":
            menu_read_employees()
        elif choice == "2":
            menu_create_employee()
        elif choice == "3":
            menu_update_salary()
        elif choice == "4":
            menu_delete_employee()
        elif choice == "5":
            run_demo()
        elif choice == "6":
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Please select 1-6.")
        
        input("\nPress Enter to continue...")


if __name__ == "__main__":
    main()


