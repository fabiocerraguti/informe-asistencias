from datetime import date

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase


class TestDateValidation(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Wizard = cls.env["hr.attendance.report.wizard"]

    def test_date_from_after_date_to(self):
        """Custom: 'From' later than 'To' raises an error."""
        with self.assertRaises(ValidationError):
            self.Wizard.create(
                {
                    "period": "custom",
                    "date_from": date(2026, 10, 31),
                    "date_to": date(2026, 10, 1),
                }
            )

    def test_valid_dates(self):
        """Custom: valid dates are saved without error."""
        wizard = self.Wizard.create(
            {
                "period": "custom",
                "date_from": date(2026, 10, 1),
                "date_to": date(2026, 10, 31),
            }
        )
        self.assertEqual(wizard.date_from, date(2026, 10, 1))
        self.assertEqual(wizard.date_to, date(2026, 10, 31))

    def test_summer_date_does_not_exist(self):
        """A summer schedule with a non-existent date cannot be saved."""
        summer = self.env["resource.calendar"].create({"name": "Intensivo de prueba"})
        with self.assertRaises(ValidationError):
            self.env["resource.calendar"].create(
                {
                    "name": "Horario de prueba",
                    "summer_calendar_id": summer.id,
                    "summer_end_day": 31,
                    "summer_end_month": "6",
                }
            )
