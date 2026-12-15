from datetime import date

from odoo import api, fields, models
from odoo.exceptions import ValidationError

from odoo.addons.resource.models.utils import Intervals

MONTHS = [
    ("1", "Enero"),
    ("2", "Febrero"),
    ("3", "Marzo"),
    ("4", "Abril"),
    ("5", "Mayo"),
    ("6", "Junio"),
    ("7", "Julio"),
    ("8", "Agosto"),
    ("9", "Septiembre"),
    ("10", "Octubre"),
    ("11", "Noviembre"),
    ("12", "Diciembre"),
]


class ResourceCalendar(models.Model):
    _inherit = "resource.calendar"

    summer_calendar_id = fields.Many2one(
        "resource.calendar",
        string="Horario de verano",
        help="Horario que se usa automáticamente entre las fechas de inicio y fin, "
        "todos los años. Déjalo vacío si este horario no tiene jornada de verano.",
    )
    summer_start_day = fields.Integer(
        string="Día de inicio",
        default=1,
        help="Día en que empieza la jornada de verano",
    )
    summer_start_month = fields.Selection(
        MONTHS,
        string="Mes de inicio",
        default="7",
        help="Mes en que empieza la jornada de verano",
    )
    summer_end_day = fields.Integer(
        string="Día de fin",
        default=31,
        help="Último día de la jornada de verano, incluido",
    )
    summer_end_month = fields.Selection(
        MONTHS,
        string="Mes de fin",
        default="8",
        help="Mes en que termina la jornada de verano",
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
                        self.env._("Las fechas del horario de verano no son válidas.")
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
