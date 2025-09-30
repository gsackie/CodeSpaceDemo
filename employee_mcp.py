#!/usr/bin/env python3
"""
MCP Server for Employee Database
Provides safe database access tools for AI assistants with guardrails.
"""

import asyncio
import logging
from typing import Any, Dict, List, Optional

from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.types import (
    CallToolRequest,
    CallToolResult,
    ListToolsRequest,
    ListToolsResult,
    Tool,
    TextContent,
)

from crud_app import create_employee, read_employees, update_salary, delete_employee

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create MCP server
server = Server("employee-database")


@server.list_tools()
async def list_tools() -> ListToolsResult:
    """List available database tools."""
    return ListToolsResult(
        tools=[
            Tool(
                name="read_employees",
                description="Read all employees from the database",
                inputSchema={
                    "type": "object",
                    "properties": {},
                    "additionalProperties": False
                }
            ),
            Tool(
                name="create_employee",
                description="Create a new employee with validation",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "Employee full name"
                        },
                        "department": {
                            "type": "string",
                            "description": "Department name"
                        },
                        "hire_date": {
                            "type": "string",
                            "description": "Hire date in YYYY-MM-DD format"
                        },
                        "salary": {
                            "type": "number",
                            "description": "Annual salary (must be positive)"
                        }
                    },
                    "required": ["name", "department", "hire_date", "salary"],
                    "additionalProperties": False
                }
            ),
            Tool(
                name="update_salary",
                description="Update an employee's salary by ID",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "employee_id": {
                            "type": "integer",
                            "description": "Employee ID to update"
                        },
                        "new_salary": {
                            "type": "number",
                            "description": "New annual salary (must be positive)"
                        }
                    },
                    "required": ["employee_id", "new_salary"],
                    "additionalProperties": False
                }
            ),
            Tool(
                name="delete_employee",
                description="Delete an employee by ID (with confirmation)",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "employee_id": {
                            "type": "integer",
                            "description": "Employee ID to delete"
                        }
                    },
                    "required": ["employee_id"],
                    "additionalProperties": False
                }
            )
        ]
    )


@server.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> CallToolResult:
    """Execute database operations with guardrails."""
    
    try:
        if name == "read_employees":
            return await handle_read_employees()
        
        elif name == "create_employee":
            return await handle_create_employee(arguments)
        
        elif name == "update_salary":
            return await handle_update_salary(arguments)
        
        elif name == "delete_employee":
            return await handle_delete_employee(arguments)
        
        else:
            return CallToolResult(
                content=[TextContent(type="text", text=f"Unknown tool: {name}")]
            )
    
    except Exception as e:
        logger.error(f"Tool execution error: {e}")
        return CallToolResult(
            content=[TextContent(type="text", text=f"Error: {str(e)}")]
        )


async def handle_read_employees() -> CallToolResult:
    """Read all employees with guardrails."""
    try:
        employees = read_employees()
        
        if not employees:
            return CallToolResult(
                content=[TextContent(type="text", text="No employees found in database.")]
            )
        
        # Format output
        result = f"Found {len(employees)} employees:\n\n"
        result += f"{'ID':<3} {'Name':<20} {'Department':<12} {'Hire Date':<12} {'Salary':<10}\n"
        result += "-" * 60 + "\n"
        
        for emp in employees:
            salary_str = f"${emp['salary']:,.0f}" if emp['salary'] else "N/A"
            dept = emp.get('department', 'N/A')
            result += f"{emp['id']:<3} {emp['name']:<20} {dept:<12} {emp['hire_date']:<12} {salary_str:<10}\n"
        
        return CallToolResult(
            content=[TextContent(type="text", text=result)]
        )
    
    except Exception as e:
        return CallToolResult(
            content=[TextContent(type="text", text=f"Error reading employees: {str(e)}")]
        )


async def handle_create_employee(arguments: Dict[str, Any]) -> CallToolResult:
    """Create employee with validation guardrails."""
    name = arguments.get("name", "").strip()
    department = arguments.get("department", "").strip()
    hire_date = arguments.get("hire_date", "").strip()
    salary = arguments.get("salary", 0)
    
    # Validation guardrails
    if not name:
        return CallToolResult(
            content=[TextContent(type="text", text="Error: Employee name is required")]
        )
    
    if len(name) > 100:
        return CallToolResult(
            content=[TextContent(type="text", text="Error: Employee name too long (max 100 characters)")]
        )
    
    if not department:
        return CallToolResult(
            content=[TextContent(type="text", text="Error: Department is required")]
        )
    
    if not hire_date or len(hire_date) != 10 or hire_date[4] != '-' or hire_date[7] != '-':
        return CallToolResult(
            content=[TextContent(type="text", text="Error: Hire date must be in YYYY-MM-DD format")]
        )
    
    if not isinstance(salary, (int, float)) or salary <= 0:
        return CallToolResult(
            content=[TextContent(type="text", text="Error: Salary must be a positive number")]
        )
    
    if salary > 1000000:  # Guardrail: max salary
        return CallToolResult(
            content=[TextContent(type="text", text="Error: Salary exceeds maximum allowed (1,000,000)")]
        )
    
    try:
        emp_id = create_employee(name, department, hire_date, float(salary))
        return CallToolResult(
            content=[TextContent(type="text", text=f"✅ Successfully created employee '{name}' with ID {emp_id}")]
        )
    
    except Exception as e:
        return CallToolResult(
            content=[TextContent(type="text", text=f"Error creating employee: {str(e)}")]
        )


async def handle_update_salary(arguments: Dict[str, Any]) -> CallToolResult:
    """Update salary with validation guardrails."""
    employee_id = arguments.get("employee_id")
    new_salary = arguments.get("new_salary")
    
    # Validation guardrails
    if not isinstance(employee_id, int) or employee_id <= 0:
        return CallToolResult(
            content=[TextContent(type="text", text="Error: Employee ID must be a positive integer")]
        )
    
    if not isinstance(new_salary, (int, float)) or new_salary <= 0:
        return CallToolResult(
            content=[TextContent(type="text", text="Error: New salary must be a positive number")]
        )
    
    if new_salary > 1000000:  # Guardrail: max salary
        return CallToolResult(
            content=[TextContent(type="text", text="Error: Salary exceeds maximum allowed (1,000,000)")]
        )
    
    try:
        rows_updated = update_salary(employee_id, float(new_salary))
        
        if rows_updated > 0:
            return CallToolResult(
                content=[TextContent(type="text", text=f"✅ Successfully updated salary for employee ID {employee_id} to ${new_salary:,.0f}")]
            )
        else:
            return CallToolResult(
                content=[TextContent(type="text", text=f"❌ No employee found with ID {employee_id}")]
            )
    
    except Exception as e:
        return CallToolResult(
            content=[TextContent(type="text", text=f"Error updating salary: {str(e)}")]
        )


async def handle_delete_employee(arguments: Dict[str, Any]) -> CallToolResult:
    """Delete employee with confirmation guardrails."""
    employee_id = arguments.get("employee_id")
    
    # Validation guardrails
    if not isinstance(employee_id, int) or employee_id <= 0:
        return CallToolResult(
            content=[TextContent(type="text", text="Error: Employee ID must be a positive integer")]
        )
    
    # Safety check: Don't allow deletion of employee ID 1-5 (demo data)
    if employee_id <= 5:
        return CallToolResult(
            content=[TextContent(type="text", text=f"Error: Cannot delete demo employee ID {employee_id}. Only test employees (ID > 5) can be deleted.")]
        )
    
    try:
        rows_deleted = delete_employee(employee_id)
        
        if rows_deleted > 0:
            return CallToolResult(
                content=[TextContent(type="text", text=f"✅ Successfully deleted employee ID {employee_id}")]
            )
        else:
            return CallToolResult(
                content=[TextContent(type="text", text=f"❌ No employee found with ID {employee_id}")]
            )
    
    except Exception as e:
        return CallToolResult(
            content=[TextContent(type="text", text=f"Error deleting employee: {str(e)}")]
        )


async def main():
    """Run the MCP server."""
    from mcp.server.stdio import stdio_server
    
    logger.info("Starting Employee Database MCP Server...")
    
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="employee-database",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=None,
                    experimental_capabilities=None,
                ),
            ),
        )


if __name__ == "__main__":
    asyncio.run(main())
