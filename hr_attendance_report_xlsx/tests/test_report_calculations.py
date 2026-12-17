from datetime import date, datetime

from odoo.tests import TransactionCase


class TestReportCalculations(TransactionCase):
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

        cls.env["hr.attendance"].create(
            {
                "employee_id": cls.employee.id,
                "check_in": "2025-09-01 07:00:00",
                "check_out": "2025-09-01 15:00:00",
            }
        )
        cls.Wizard = cls.env["hr.attendance.report.wizard"]

        cls.leave_type = cls.env["hr.leave.type"].create(
            {
                "name": "Baja de prueba",
                "requires_allocation": "no",
                "leave_validation_type": "no_validation",
            }
        )

        cls.leave_type_approval = cls.env["hr.leave.type"].create(
            {
                "name": "Vacaciones de prueba",
                "requires_allocation": "no",
                "leave_validation_type": "hr",
            }
        )

    def _create_wizard(self, date_from, date_to, employee=None):
        employee = employee or self.employee
        return self.Wizard.create(
            {
                "period": "custom",
                "date_from": date_from,
                "date_to": date_to,
                "employee_ids": [(6, 0, [employee.id])],
            }
        )

    def test_theoretical_full_week(self):
        """Semana completa sin fichajes: Teórico 40 h y Validación −40 h."""
        wizard = self.Wizard.create(
            {
                "period": "custom",
                "date_from": date(2025, 10, 6),
                "date_to": date(2025, 10, 12),
                "employee_ids": [(6, 0, [self.employee.id])],
            }
        )
        rows = wizard._get_period_data(self.env["hr.attendance"])
        self.assertEqual(len(rows), 1)
        week = rows[0]
        self.assertEqual(week["theoretical_hours"], 40)
        self.assertEqual(week["worked_hours"], 0)
        self.assertEqual(week["validation_hours"], -40)

    def test_real_and_validation(self):
        """Ficha de 8 a 16 de lunes a viernes: Real 35 h (sin la hora de comer)."""
        attendances = self.env["hr.attendance"]
        for day in range(6, 11):
            attendances |= self.env["hr.attendance"].create(
                {
                    "employee_id": self.employee.id,
                    "check_in": f"2025-10-{day:02d} 06:00:00",
                    "check_out": f"2025-10-{day:02d} 14:00:00",
                }
            )
        wizard = self._create_wizard(date(2025, 10, 6), date(2025, 10, 12))
        rows = wizard._get_period_data(attendances)
        self.assertEqual(len(rows), 1)
        week = rows[0]
        self.assertAlmostEqual(week["worked_hours"], 35)
        self.assertAlmostEqual(week["validation_hours"], -5)

    def test_approved_leaves(self):
        """Un día de baja aprobada: Teórico 32 h y Ausencias 8 h."""
        leave = self.env["hr.leave"].create(
            {
                "employee_id": self.employee.id,
                "holiday_status_id": self.leave_type.id,
                "request_date_from": date(2025, 10, 8),
                "request_date_to": date(2025, 10, 8),
            }
        )
        self.assertEqual(leave.state, "validate")
        wizard = self._create_wizard(date(2025, 10, 6), date(2025, 10, 12))
        rows = wizard._get_period_data(self.env["hr.attendance"])
        self.assertEqual(len(rows), 1)
        week = rows[0]
        self.assertAlmostEqual(week["theoretical_hours"], 32)
        self.assertAlmostEqual(week["leave_hours"], 8)

    def test_pending_leave_not_deducted(self):
        """Un día de vacaciones pendiente: no descuenta del teórico."""
        leave = self.env["hr.leave"].create(
            {
                "employee_id": self.employee.id,
                "holiday_status_id": self.leave_type_approval.id,
                "request_date_from": date(2025, 10, 8),
                "request_date_to": date(2025, 10, 8),
            }
        )
        self.assertEqual(leave.state, "confirm")
        wizard = self._create_wizard(date(2025, 10, 6), date(2025, 10, 12))
        week = wizard._get_period_data(self.env["hr.attendance"])[0]
        self.assertAlmostEqual(week["theoretical_hours"], 40)
        self.assertAlmostEqual(week["leave_hours"], 0)

    def test_public_holiday(self):
        """Un festivo reduce el teórico, pero no cuenta como ausencia."""
        self.env["resource.calendar.leaves"].create(
            {
                "name": "Festivo de prueba",
                "calendar_id": self.calendar.id,
                "date_from": "2025-10-07 22:00:00",
                "date_to": "2025-10-08 21:59:59",
            }
        )
        wizard = self._create_wizard(date(2025, 10, 6), date(2025, 10, 12))
        week = wizard._get_period_data(self.env["hr.attendance"])[0]
        self.assertAlmostEqual(week["theoretical_hours"], 32)
        self.assertAlmostEqual(week["leave_hours"], 0)

    def test_start_day_mid_week(self):
        """Primer fichaje un miércoles: Teórico solo desde ese día (24 h)."""
        new_employee = self.env["hr.employee"].create(
            {"name": "Empleado nuevo", "resource_calendar_id": self.calendar.id}
        )
        self.env["hr.attendance"].create(
            {
                "employee_id": new_employee.id,
                "check_in": "2025-10-08 06:00:00",
                "check_out": "2025-10-08 14:00:00",
            }
        )
        wizard = self._create_wizard(
            date(2025, 10, 6), date(2025, 10, 12), employee=new_employee
        )
        week = wizard._get_period_data(self.env["hr.attendance"])[0]
        self.assertEqual(week["date_from"], date(2025, 10, 8))
        self.assertAlmostEqual(week["theoretical_hours"], 24)

    def test_theoretical_part_time(self):
        """Horario de 20 h: el teórico de una semana completa es 20 h."""
        lines = []
        for day in range(5):
            lines.append(
                (
                    0,
                    0,
                    {
                        "name": f"Día {day}",
                        "dayofweek": str(day),
                        "hour_from": 9,
                        "hour_to": 13,
                        "day_period": "morning",
                    },
                )
            )
        calendar = self.env["resource.calendar"].create(
            {
                "name": "Horario de prueba 20 h",
                "tz": "Europe/Madrid",
                "attendance_ids": lines,
            }
        )
        employee = self.env["hr.employee"].create(
            {"name": "Empleado de 20 h", "resource_calendar_id": calendar.id}
        )
        self.env["hr.attendance"].create(
            {
                "employee_id": employee.id,
                "check_in": "2025-09-01 07:00:00",
                "check_out": "2025-09-01 11:00:00",
            }
        )
        wizard = self._create_wizard(date(2025, 10, 6), date(2025, 10, 12), employee)
        week = wizard._get_period_data(self.env["hr.attendance"])[0]
        self.assertAlmostEqual(week["theoretical_hours"], 20)

    def test_summer_calendar(self):
        """Con horario de verano, julio usa el intensivo y junio el normal."""
        lines = []
        for day in range(5):
            lines.append(
                (
                    0,
                    0,
                    {
                        "name": f"Intensivo {day}",
                        "dayofweek": str(day),
                        "hour_from": 8,
                        "hour_to": 15,
                        "day_period": "morning",
                    },
                )
            )

        summer = self.env["resource.calendar"].create(
            {
                "name": "Intensivo de prueba",
                "tz": "Europe/Madrid",
                "attendance_ids": lines,
            }
        )
        self.calendar.summer_calendar_id = summer
        employee = self.env["hr.employee"].create(
            {"name": "Empleado de verano", "resource_calendar_id": self.calendar.id}
        )
        self.env["hr.attendance"].create(
            {
                "employee_id": employee.id,
                "check_in": "2025-01-02 07:00:00",
                "check_out": "2025-01-02 15:00:00",
            }
        )
        wizard = self._create_wizard(date(2025, 6, 23), date(2025, 7, 13), employee)
        rows = wizard._get_period_data(self.env["hr.attendance"])
        theoretical = [row["theoretical_hours"] for row in rows]
        self.assertEqual(theoretical, [40, 36, 35])

    def test_week_starts_mid_period(self):
        """Si el periodo empieza en jueves, la semana solo cuenta desde el jueves"""
        wizard = self._create_wizard(date(2025, 10, 9), date(2025, 10, 12))
        rows = wizard._get_period_data(self.env["hr.attendance"])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["date_from"], date(2025, 10, 9))
        self.assertAlmostEqual(rows[0]["theoretical_hours"], 16)

    def test_summary_adds_up_weeks(self):
        """El Resumen suma las horas de todas las semanas del empleado."""
        attendances = self.env["hr.attendance"].create(
            [
                {
                    "employee_id": self.employee.id,
                    "check_in": "2025-10-06 06:00:00",
                    "check_out": "2025-10-06 14:00:00",
                },
                {
                    "employee_id": self.employee.id,
                    "check_in": "2025-10-13 06:00:00",
                    "check_out": "2025-10-13 14:00:00",
                },
            ]
        )
        wizard = self._create_wizard(date(2025, 10, 6), date(2025, 10, 19))
        weeks = wizard._get_period_data(attendances)
        summary = wizard._get_summary_data(weeks)
        self.assertEqual(len(weeks), 2)
        self.assertEqual(len(summary), 1)
        self.assertEqual(summary[0]["days"], 2)
        self.assertAlmostEqual(summary[0]["worked_hours"], 14)
        self.assertAlmostEqual(summary[0]["theoretical_hours"], 80)
        self.assertAlmostEqual(summary[0]["validation_hours"], -66)

    def test_month_grouping(self):
        """Agrupado por meses, cada mes cuenta solo sus días."""
        wizard = self._create_wizard(date(2025, 9, 29), date(2025, 10, 5))
        rows = wizard._get_period_data(self.env["hr.attendance"], "month")
        theoretical = [row["theoretical_hours"] for row in rows]
        self.assertEqual(theoretical, [16, 24])

    def test_show_monthly(self):
        """La hoja Mensual solo sale si el periodo abarca más de un mes."""
        one_month = self._create_wizard(date(2025, 10, 1), date(2025, 10, 31))
        two_months = self._create_wizard(date(2025, 9, 29), date(2025, 10, 5))
        self.assertFalse(one_month._show_monthly())
        self.assertTrue(two_months._show_monthly())

    def test_year_period_dates(self):
        """Al elegir un año, el periodo va del 1 de enero al 31 de diciembre."""
        wizard = self.Wizard.create({"period": "year", "year": "2025"})
        self.assertEqual(wizard.date_from, date(2025, 1, 1))
        self.assertEqual(wizard.date_to, date(2025, 12, 31))

    def test_intensive_calendar_from_data(self):
        """El módulo crea el horario Intensivo de 8 a 15, 35 h a la semana."""
        intensive = self.env.ref(
            "hr_attendance_report_xlsx.resource_calendar_intensive"
        )
        self.assertEqual(len(intensive.attendance_ids), 5)
        self.assertAlmostEqual(
            sum(intensive.attendance_ids.mapped("duration_hours")), 35
        )
        self.assertEqual(intensive.full_time_required_hours, 35)

    def test_hours_per_day_in_summer(self):
        """La jornada del Resumen tiene en cuenta el horario de verano."""
        intensive = self.env.ref(
            "hr_attendance_report_xlsx.resource_calendar_intensive"
        )
        calendar = self.env["resource.calendar"].create(
            {
                "name": "Jornada de prueba",
                "summer_calendar_id": intensive.id,
                "summer_start_day": 1,
                "summer_start_month": "7",
                "summer_end_day": 31,
                "summer_end_month": "8",
            }
        )
        normal = calendar.hours_per_day
        summer = intensive.hours_per_day
        cases = [
            (date(2025, 10, 6), date(2025, 10, 12), normal),
            (date(2025, 7, 7), date(2025, 7, 13), summer),
            (
                date(2025, 6, 23),
                date(2025, 7, 6),
                f"{normal:g} / {summer:g} en verano",
            ),
        ]
        for date_from, date_to, expected in cases:
            with self.subTest(date_from=date_from):
                wizard = self.env["hr.attendance.report.wizard"].create(
                    {"period": "custom", "date_from": date_from, "date_to": date_to}
                )
                self.assertEqual(wizard._get_hours_per_day(calendar), expected)

    def test_export_several_months(self):
        """Un periodo de varios meses genera el Excel con la hoja Mensual."""
        employee = self.env["hr.employee"].create({"name": "Varios meses"})
        for day in (6, 7):
            for month in (10, 11):
                self.env["hr.attendance"].create(
                    {
                        "employee_id": employee.id,
                        "check_in": datetime(2025, month, day, 8, 0),
                        "check_out": datetime(2025, month, day, 16, 0),
                    }
                )
        wizard = self.env["hr.attendance.report.wizard"].create(
            {
                "period": "custom",
                "date_from": date(2025, 10, 1),
                "date_to": date(2025, 11, 30),
                "include_attendances": True,
                "employee_ids": [(6, 0, [employee.id])],
            }
        )
        self.assertTrue(wizard._show_monthly())
        action = wizard.action_export_excel()
        self.assertEqual(action["type"], "ir.actions.act_url")
