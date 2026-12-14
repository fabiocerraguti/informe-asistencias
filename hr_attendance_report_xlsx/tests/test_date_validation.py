from datetime import date

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase


class TestDateValidation(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Wizard = cls.env["hr.attendance.report.wizard"]

    def test_date_from_after_date_to(self):
        """Personalizado: 'Desde' posterior a 'Hasta' da error."""
        with self.assertRaises(ValidationError):
            self.Wizard.create(
                {
                    "period": "custom",
                    "date_from": date(2026, 10, 31),
                    "date_to": date(2026, 10, 1),
                }
            )

    def test_valid_dates(self):
        """Personalizado: con fechas correctas se crea sin error."""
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
        """No se puede guardar un horario de verano con una fecha que no existe."""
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
