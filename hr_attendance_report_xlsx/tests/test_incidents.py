from datetime import date, datetime

from odoo import fields
from odoo.tests import TransactionCase


class TestIncidents(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.tz = "Europe/Madrid"
        cls.calendar = cls.env["resource.calendar"].create(
            {"name": "Horario de prueba 40 h", "tz": "Europe/Madrid"}
        )
        cls.employee = cls.env["hr.employee"].create(
            {"name": "Empleado de prueba", "resource_calendar_id": cls.calendar.id}
        )
        cls.Wizard = cls.env["hr.attendance.report.wizard"]

        cls.leave_type = cls.env["hr.leave.type"].create(
            {
                "name": "Vacaciones de prueba",
                "requires_allocation": "no",
                "leave_validation_type": "hr",
            }
        )

        cls.leave_type_no_validation = cls.env["hr.leave.type"].create(
            {
                "name": "Baja de prueba",
                "requires_allocation": "no",
                "leave_validation_type": "no_validation",
            }
        )

    def _create_wizard(self, date_from, date_to):
        return self.Wizard.create(
            {
                "period": "custom",
                "date_from": date_from,
                "date_to": date_to,
                "employee_ids": [(6, 0, [self.employee.id])],
            }
        )

    def test_missing_checkout(self):
        """An attendance without check-out appears as an incident."""
        attendance = self.env["hr.attendance"].create(
            {"employee_id": self.employee.id, "check_in": "2025-10-06 07:00:00"}
        )
        wizard = self._create_wizard(date(2025, 10, 6), date(2025, 10, 6))
        incidents = wizard._get_incidents(attendance)
        self.assertEqual(len(incidents), 1)
        self.assertEqual(incidents[0]["type"], "Missing check-out")
        self.assertEqual(incidents[0]["date"], date(2025, 10, 6))
        self.assertEqual(incidents[0]["detail"], "Check-in at 09:00 with no check-out")

    def test_open_attendance_today_is_not_incident(self):
        """Someone who checked in today and is still working is not an incident."""
        self.env["hr.attendance"].create(
            {"employee_id": self.employee.id, "check_in": fields.Datetime.now()}
        )
        today = fields.Date.context_today(self.Wizard)
        wizard = self._create_wizard(today, today)
        attendances = self.env["hr.attendance"].search(wizard._get_attendance_domain())
        types = {incident["type"] for incident in wizard._get_incidents(attendances)}
        self.assertNotIn("Missing check-out", types)

    def test_pending_leave(self):
        """A leave not approved appears as an incident."""
        self.env["hr.leave"].create(
            {
                "employee_id": self.employee.id,
                "holiday_status_id": self.leave_type.id,
                "request_date_from": date(2025, 10, 8),
                "request_date_to": date(2025, 10, 8),
                "state": "confirm",
            }
        )
        wizard = self._create_wizard(date(2025, 10, 6), date(2025, 10, 12))
        incidents = wizard._get_incidents(self.env["hr.attendance"])
        pending = [i for i in incidents if i["type"] == "Pending leave"]
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0]["date"], date(2025, 10, 8))

    def test_missing_day(self):
        """A working day without attendances appears as an incident."""
        attendance = self.env["hr.attendance"].create(
            {
                "employee_id": self.employee.id,
                "check_in": "2025-10-06 06:00:00",
                "check_out": "2025-10-06 14:00:00",
            }
        )
        wizard = self._create_wizard(date(2025, 10, 6), date(2025, 10, 7))
        incidents = wizard._get_incidents(attendance)
        missing = [i for i in incidents if i["type"] == "Day without check-in"]
        self.assertEqual(len(missing), 1)
        self.assertEqual(missing[0]["date"], date(2025, 10, 7))
        self.assertEqual(
            missing[0]["detail"], "Should have worked 8 h and there are no check-ins"
        )

    def test_missing_day_ignores_approved_leave(self):
        """A day with an approved leave is not a day without check-in."""
        attendance = self.env["hr.attendance"].create(
            {
                "employee_id": self.employee.id,
                "check_in": "2025-10-06 06:00:00",
                "check_out": "2025-10-06 14:00:00",
            }
        )
        self.env["hr.leave"].create(
            {
                "employee_id": self.employee.id,
                "holiday_status_id": self.leave_type_no_validation.id,
                "request_date_from": date(2025, 10, 7),
                "request_date_to": date(2025, 10, 7),
            }
        )
        wizard = self._create_wizard(date(2025, 10, 6), date(2025, 10, 7))
        incidents = wizard._get_incidents(attendance)
        missing = [i for i in incidents if i["type"] == "Day without check-in"]
        self.assertEqual(len(missing), 0)

    def test_missing_day_ignores_public_holiday(self):
        """A public holiday is not a day without check-in."""
        attendance = self.env["hr.attendance"].create(
            {
                "employee_id": self.employee.id,
                "check_in": "2025-10-06 06:00:00",
                "check_out": "2025-10-06 14:00:00",
            }
        )
        self.env["resource.calendar.leaves"].create(
            {
                "name": "Festivo de prueba",
                "calendar_id": self.calendar.id,
                "date_from": "2025-10-06 22:00:00",
                "date_to": "2025-10-07 21:59:59",
            }
        )
        wizard = self._create_wizard(date(2025, 10, 6), date(2025, 10, 7))
        incidents = wizard._get_incidents(attendance)
        missing = [i for i in incidents if i["type"] == "Day without check-in"]
        self.assertEqual(len(missing), 0)

    def test_missing_day_before_start_date(self):
        """Days before the start date are not days without check-in."""
        attendance = self.env["hr.attendance"].create(
            {
                "employee_id": self.employee.id,
                "check_in": "2025-10-08 06:00:00",
                "check_out": "2025-10-08 14:00:00",
            }
        )
        wizard = self._create_wizard(date(2025, 10, 6), date(2025, 10, 8))
        incidents = wizard._get_incidents(attendance)
        missing = [i for i in incidents if i["type"] == "Day without check-in"]
        self.assertEqual(len(missing), 0)

    def test_overtime(self):
        """More than 1 h of overtime in a day is an incident; less than 1 h is not."""
        attendances = self.env["hr.attendance"].create(
            [
                {
                    "employee_id": self.employee.id,
                    "check_in": "2025-10-06 06:00:00",
                    "check_out": "2025-10-06 16:30:00",
                },
                {
                    "employee_id": self.employee.id,
                    "check_in": "2025-10-07 06:00:00",
                    "check_out": "2025-10-07 15:30:00",
                },
            ]
        )
        wizard = self._create_wizard(date(2025, 10, 6), date(2025, 10, 7))
        incidents = wizard._get_incidents(attendances)
        overtime = [i for i in incidents if i["type"] == "Overtime"]
        self.assertEqual(len(overtime), 1)
        self.assertEqual(overtime[0]["date"], date(2025, 10, 6))
        self.assertEqual(overtime[0]["detail"], "1:30 h more than planned")

    def test_overtime_exactly_one_hour(self):
        """Exactly 1 h of overtime is not an incident (it must be more than 1 h)."""
        attendance = self.env["hr.attendance"].create(
            {
                "employee_id": self.employee.id,
                "check_in": "2025-10-06 06:00:00",
                "check_out": "2025-10-06 16:00:00",
            }
        )
        wizard = self._create_wizard(date(2025, 10, 6), date(2025, 10, 6))
        incidents = wizard._get_incidents(attendance)
        overtime = [i for i in incidents if i["type"] == "Overtime"]
        self.assertEqual(len(overtime), 0)

    def test_no_missing_days_after_departure(self):
        """After the departure date there are no days without check-in."""
        self.env["hr.attendance"].create(
            {
                "employee_id": self.employee.id,
                "check_in": datetime(2025, 10, 6, 8, 0),
                "check_out": datetime(2025, 10, 6, 16, 0),
            }
        )
        self.employee.departure_date = date(2025, 10, 8)
        wizard = self._create_wizard(date(2025, 10, 6), date(2025, 10, 10))
        attendances = self.env["hr.attendance"].search(wizard._get_attendance_domain())
        days = {
            incident["date"]
            for incident in wizard._get_incidents(attendances)
            if incident["type"] == "Day without check-in"
        }
        self.assertEqual(days, {date(2025, 10, 7), date(2025, 10, 8)})
