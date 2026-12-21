from datetime import date
from unittest import SkipTest

from odoo.tests import TransactionCase, new_test_user


class TestTelework(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if "berpia.wfh.calendar" not in cls.env:
            raise SkipTest("The berpia_wfh module is not installed")
        cls.admin_user = new_test_user(
            cls.env,
            login="attendance_admin",
            groups="base.group_user,hr_attendance.group_hr_attendance_manager",
        )
        cls.officer_user = new_test_user(
            cls.env,
            login="officer",
            groups="base.group_user,hr_attendance.group_hr_attendance_officer",
        )
        cls.employee_user = new_test_user(
            cls.env, login="employee", groups="base.group_user"
        )
        Employee = cls.env["hr.employee"]
        cls.officer = Employee.create(
            {"name": "Officer", "user_id": cls.officer_user.id}
        )
        cls.team_member = Employee.create(
            {"name": "Team member", "attendance_manager_id": cls.officer_user.id}
        )
        cls.employee = Employee.create(
            {"name": "Employee", "user_id": cls.employee_user.id}
        )
        cls.other = Employee.create({"name": "Other employee"})

        cls._add_telework(cls.employee, date(2025, 10, 6), "approved")
        cls._add_telework(cls.employee, date(2025, 10, 7), "requested")
        cls._add_telework(cls.employee, date(2025, 10, 8), "rejected")
        cls._add_telework(cls.employee, date(2025, 10, 9), "draft")
        cls._add_telework(cls.team_member, date(2025, 10, 6), "approved")
        cls._add_telework(cls.other, date(2025, 10, 6), "approved")

    @classmethod
    def _add_telework(cls, employee, day, state):
        record = cls.env["berpia.wfh.calendar"].create(
            {"employee_id": employee.id, "date": day, "reason": "Test"}
        )
        record.state = state

    def _wizard(self, user):
        return (
            self.env["hr.attendance.report.wizard"]
            .with_user(user)
            .create(
                {
                    "period": "custom",
                    "date_from": date(2025, 10, 6),
                    "date_to": date(2025, 10, 12),
                }
            )
        )

    def test_sheet_shows_approved_and_requested(self):
        """The sheet shows approved and requested days, not rejected or drafts."""
        telework = self._wizard(self.employee_user)._get_telework()
        rows = {(row["date"], row["state"]) for row in telework}
        self.assertEqual(
            rows,
            {(date(2025, 10, 6), "Approved"), (date(2025, 10, 7), "Requested")},
        )

    def test_fichajes_column_only_approved(self):
        """The Attendances column only counts approved days."""
        days = self._wizard(self.employee_user)._get_telework_days()
        self.assertEqual(days, {(self.employee.id, date(2025, 10, 6))})

    def test_employee_sees_only_own_telework(self):
        """An employee without a role only sees his own telework."""
        telework = self._wizard(self.employee_user)._get_telework()
        self.assertEqual({row["employee"] for row in telework}, {"Employee"})
