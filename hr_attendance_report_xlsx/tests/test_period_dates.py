from datetime import date

from odoo.tests import TransactionCase


class TestPeriodDates(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Wizard = cls.env["hr.attendance.report.wizard"]

    def test_month_february(self):
        """Month: February goes from the 1st to the 28th."""
        wizard = self.Wizard.create({"period": "month", "year": "2026", "month": "2"})
        self.assertEqual(wizard.date_from, date(2026, 2, 1))
        self.assertEqual(wizard.date_to, date(2026, 2, 28))

    def test_month_december(self):
        """Month: December goes from the 1st to the 31st."""
        wizard = self.Wizard.create({"period": "month", "year": "2026", "month": "12"})
        self.assertEqual(wizard.date_from, date(2026, 12, 1))
        self.assertEqual(wizard.date_to, date(2026, 12, 31))
