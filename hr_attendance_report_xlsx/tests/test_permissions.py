from datetime import date, datetime

from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user

from odoo.addons.hr_attendance_report_xlsx.hooks import EMPLOYEE_MENUS, uninstall_hook


class TestPermissions(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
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

    def _employees_seen_by(self, user):
        wizard = (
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
        return wizard._get_report_employees()

    def test_admin_sees_everyone(self):
        """The administrator sees every employee."""
        employees = self._employees_seen_by(self.admin_user)
        self.assertIn(self.officer, employees)
        self.assertIn(self.team_member, employees)
        self.assertIn(self.employee, employees)
        self.assertIn(self.other, employees)

    def test_officer_sees_himself_and_team(self):
        """The officer sees himself and his team, and nobody else."""
        employees = self._employees_seen_by(self.officer_user)
        self.assertEqual(employees, self.officer | self.team_member)

    def test_employee_sees_only_himself(self):
        """An employee without a role only sees himself."""
        employees = self._employees_seen_by(self.employee_user)
        self.assertEqual(employees, self.employee)

    def test_every_role_can_export(self):
        """The three kinds of users can export the whole Excel."""
        for user in (self.admin_user, self.officer_user, self.employee_user):
            with self.subTest(user=user.login):
                wizard = (
                    self.env["hr.attendance.report.wizard"]
                    .with_user(user)
                    .create(
                        {
                            "period": "custom",
                            "date_from": date(2025, 10, 6),
                            "date_to": date(2025, 10, 12),
                            "include_attendances": True,
                        }
                    )
                )
                wizard.action_export_excel()
                self.assertTrue(wizard.excel_file)

    def test_employee_sees_only_his_leaves(self):
        """An employee without a role only sees his own leaves."""
        leave_type = self.env["hr.leave.type"].create(
            {
                "name": "Test sick leave",
                "requires_allocation": "no",
                "leave_validation_type": "no_validation",
            }
        )
        for employee in (self.employee, self.other):
            self.env["hr.leave"].create(
                {
                    "employee_id": employee.id,
                    "holiday_status_id": leave_type.id,
                    "request_date_from": date(2025, 10, 8),
                    "request_date_to": date(2025, 10, 8),
                }
            )
        wizard = (
            self.env["hr.attendance.report.wizard"]
            .with_user(self.employee_user)
            .create(
                {
                    "period": "custom",
                    "date_from": date(2025, 10, 6),
                    "date_to": date(2025, 10, 12),
                }
            )
        )
        leaves = wizard._get_leaves()
        self.assertEqual(leaves.employee_id, self.employee)

    def test_dropdown_offers_only_allowed(self):
        """The officer's dropdown only offers himself and his team."""
        wizard = (
            self.env["hr.attendance.report.wizard"]
            .with_user(self.officer_user)
            .create(
                {
                    "period": "custom",
                    "date_from": date(2025, 10, 6),
                    "date_to": date(2025, 10, 12),
                }
            )
        )
        self.assertEqual(wizard.allowed_employee_ids, self.officer | self.team_member)

    def test_archived_employee_with_attendances(self):
        """An archived employee only appears if he checked in during the period."""
        Employee = self.env["hr.employee"]
        worked = Employee.create({"name": "Left after checking in"})
        not_worked = Employee.create({"name": "Left without checking in"})
        self.env["hr.attendance"].create(
            {
                "employee_id": worked.id,
                "check_in": datetime(2025, 10, 7, 8, 0),
                "check_out": datetime(2025, 10, 7, 16, 0),
            }
        )
        (worked | not_worked).write({"active": False})

        employees = self._employees_seen_by(self.admin_user)
        self.assertIn(worked, employees)
        self.assertNotIn(not_worked, employees)

    def test_report_tz_without_user_tz(self):
        """If the user has no time zone, the company schedule's one is used."""
        self.employee_user.tz = False
        wizard = (
            self.env["hr.attendance.report.wizard"]
            .with_user(self.employee_user)
            .create(
                {
                    "period": "custom",
                    "date_from": date(2025, 10, 6),
                    "date_to": date(2025, 10, 12),
                }
            )
        )
        expected = self.env.company.resource_calendar_id.tz or "UTC"
        self.assertEqual(wizard._get_report_tz(), expected)

    def test_hidden_employee_is_ignored(self):
        """A not allowed employee passed by hand is left out of the report."""
        wizard = (
            self.env["hr.attendance.report.wizard"]
            .with_user(self.employee_user)
            .create(
                {
                    "period": "custom",
                    "date_from": date(2025, 10, 6),
                    "date_to": date(2025, 10, 12),
                    "employee_ids": [(6, 0, [self.employee.id, self.other.id])],
                }
            )
        )
        self.assertEqual(wizard._get_report_employees(), self.employee)

    def test_user_cannot_access_others_report(self):
        """Each user can only open the reports he has generated."""
        Wizard = self.env["hr.attendance.report.wizard"]
        wizard = Wizard.with_user(self.admin_user).create(
            {
                "period": "custom",
                "date_from": date(2025, 10, 6),
                "date_to": date(2025, 10, 12),
            }
        )
        wizard.action_export_excel()
        self.env.flush_all()
        self.env.invalidate_all()

        self.assertTrue(wizard.read(["excel_file"])[0]["excel_file"])
        for user in (self.officer_user, self.employee_user):
            with self.subTest(user=user.login):
                other = wizard.with_user(user)
                self.assertFalse(
                    Wizard.with_user(user).search([("id", "=", wizard.id)])
                )
                with self.assertRaises(AccessError):
                    other.read(["excel_file"])
                with self.assertRaises(AccessError):
                    other.write({"include_attendances": True})

    def test_plain_employee_can_export_repeatedly(self):
        """Exporting must not depend on what Odoo has in cache."""
        for attempt in range(3):
            with self.subTest(attempt=attempt):
                wizard = (
                    self.env["hr.attendance.report.wizard"]
                    .with_user(self.employee_user)
                    .create(
                        {
                            "period": "custom",
                            "date_from": date(2025, 10, 6),
                            "date_to": date(2025, 10, 12),
                            "employee_ids": [(6, 0, [self.employee.id])],
                        }
                    )
                )
                self.env.flush_all()
                self.env.invalidate_all()
                wizard.action_export_excel()
                self.assertTrue(wizard.excel_file)

    def test_plain_employee_sees_own_attendance_menus(self):
        """An employee without a role sees the read menus, not kiosk or settings."""
        menus = self.env["ir.ui.menu"].with_user(self.employee_user).load_menus(False)
        for xmlid in (
            "hr_attendance.menu_hr_attendance_root",
            "hr_attendance.menu_hr_attendance_view_attendances",
            "hr_attendance.menu_hr_attendance_view_attendances_management",
            "hr_attendance.menu_hr_attendance_reporting",
            "hr_attendance_report_xlsx.hr_attendance_report_wizard_menu",
        ):
            with self.subTest(visible=xmlid):
                self.assertIn(self.env.ref(xmlid).id, menus)
        for name in ("menu_action_open_form", "menu_hr_attendance_settings"):
            with self.subTest(hidden=name):
                self.assertNotIn(self.env.ref(f"hr_attendance.{name}").id, menus)

    def test_uninstall_hook_restores_menu(self):
        """Uninstalling removes only the groups added by this module."""
        menu = self.env.ref("hr_attendance.menu_hr_attendance_root")
        own_reader = self.env.ref("hr_attendance.group_hr_attendance_own_reader")
        uninstall_hook(self.env)
        self.assertNotIn(self.env.ref("base.group_user"), menu.groups_id)
        self.assertIn(
            self.env.ref("hr_attendance.group_hr_attendance_officer"), menu.groups_id
        )
        for xml_id in EMPLOYEE_MENUS:
            with self.subTest(menu=xml_id):
                self.assertNotIn(own_reader, self.env.ref(xml_id).groups_id)
