from datetime import date

from odoo import api, fields, models
from odoo.exceptions import ValidationError

from odoo.addons.resource.models.utils import Intervals

MONTHS = [
    ("1", "January"),
    ("2", "February"),
    ("3", "March"),
    ("4", "Abpil"),
    ("5", "May"),
    ("6", "June"),
    ("7", "July"),
    ("8", "August"),
    ("9", "September"),
    ("10", "October"),
    ("11", "November"),
    ("12", "December"),
]


class ResourceCalendar(models.Model):
    _inherit = "resource.calendar"

    summer_calendar_id = fields.Many2one(
        "resource.calendar",
        string="Summer schedule",
        help="Schedule used automatically between the start and end dates, "
        "every year. Leave it empty if this schedule has no summer hours.",
    )
    summer_start_day = fields.Integer(
        string="Start Day",
        default=1,
        help="Day when the summer schedule starts",
    )
    summer_start_month = fields.Selection(
        MONTHS,
        string="Start Month",
        default="7",
        help="Month when the summer schedule starts",
    )
    summer_end_day = fields.Integer(
        string="End day",
        default=31,
        help="Last day of the summer schedule, included",
    )
    summer_end_month = fields.Selection(
        MONTHS,
        string="End month",
        default="8",
        help="Month when the summer schedule ends",
    )

    @api.constrains(
        "summer_calendar_id",
        "summer_start_day",
        "summer_start_month",
        "summer_end_day",
        "summer_end_month",
    )
    def _check_summer_dates(self):
        for calendar in self.filtered("summer_calendar_id"):
            for day, month in (
                (calendar.summer_start_day, calendar.summer_start_month),
                (calendar.summer_end_day, calendar.summer_end_month),
            ):
                try:
                    date(2024, int(month), day)
                except ValueError as error:
                    raise ValidationError(
                        self.env._("The summer schedule dates are not valid.")
                    ) from error

    def _is_summer_day(self, day):
        start = (int(self.summer_start_month), self.summer_start_day)
        end = (int(self.summer_end_month), self.summer_end_day)
        current = (day.month, day.day)
        if start <= end:
            return start <= current <= end
        return current >= start or current <= end

    def _attendance_intervals_batch(
        self, start_dt, end_dt, resources=None, domain=None, tz=None, lunch=False
    ):
        result = super()._attendance_intervals_batch(
            start_dt, end_dt, resources=resources, domain=domain, tz=tz, lunch=lunch
        )
        if not self.summer_calendar_id:
            return result
        summer = super(
            ResourceCalendar, self.summer_calendar_id
        )._attendance_intervals_batch(
            start_dt, end_dt, resources=resources, domain=domain, tz=tz, lunch=lunch
        )
        for key, intervals in result.items():
            normal_part = [i for i in intervals if not self._is_summer_day(i[0].date())]
            summer_part = [
                i for i in summer.get(key, []) if self._is_summer_day(i[0].date())
            ]
            result[key] = Intervals(normal_part + summer_part)
        return result
