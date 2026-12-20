from ..exceptions import NotFoundError, PermissionDeniedError
from ..models import Employee, Role
from ..repositories import EmployeeRepository

# Права ролей на операции
PERMISSIONS = {
    "manage_tables": {Role.ADMIN, Role.MANAGER},
    "manage_guests": {Role.ADMIN, Role.HOST, Role.MANAGER},
    "create_reservation": {Role.HOST, Role.MANAGER},
    "change_status": {Role.HOST, Role.WAITER, Role.MANAGER},
    "view_reports": {Role.MANAGER, Role.ADMIN},
}


class AuthService:
    def __init__(self, employees: EmployeeRepository):
        self.employees = employees

    def login(self, login: str) -> Employee:
        emp = self.employees.get_by_login(login)
        if emp is None:
            raise NotFoundError(f"сотрудник с логином '{login}' не найден")
        return emp

    @staticmethod
    def check_permission(emp: Employee, action: str) -> None:
        if emp.role not in PERMISSIONS.get(action, set()):
            raise PermissionDeniedError(f"роль '{emp.role.value}' не может выполнять '{action}'")
