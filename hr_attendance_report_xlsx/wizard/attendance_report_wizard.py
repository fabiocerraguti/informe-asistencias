import base64
import io
from datetime import date

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import date_utils
from odoo.tools.misc import xlsxwriter


class AttendanceReportWizard(models.TransientModel):
    _name = "hr.attendance.report.wizard"
    _description = "Attendance Report Wizard"
    _inherit = ["hr.attendance.report.data", "hr.attendance.report.xlsx"]

    def _get_year_selection(self):
        current_year = fields.Date.today().year
        return [
            (str(year), str(year)) for year in range(current_year - 2, current_year + 2)
        ]

    period = fields.Selection(
        [
            ("week", "Semana"),
            ("month", "Mes"),
            ("year", "Año"),
            ("custom", "Personalizado"),
        ],
        string="Periodo",
        default="month",
        required=True,
        help="Semana: elige cualquier día de la semana en 'Desde' "
        "y se elegirá la semana completa, de lunes a domingo. "
        "Mes: elige un año y mes. "
        "Año: elige un año. "
        "Personalizado: elige 'Desde' y 'Hasta'.",
    )

    year = fields.Selection(
        selection=_get_year_selection,
        string="Año",
        default=lambda self: str(fields.Date.context_today(self).year),
    )

    month = fields.Selection(
        [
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
        ],
        string="Mes",
        default=lambda self: str(fields.Date.context_today(self).month),
    )

    week = fields.Selection(
        [(str(number), str(number)) for number in range(1, 54)],
        string="Semana",
        default=lambda self: str(fields.Date.context_today(self).isocalendar().week),
    )

    date_from = fields.Date(
        string="Fecha Desde",
        required=True,
        compute="_compute_date_from",
        store=True,
        readonly=False,
        precompute=True,
    )

    date_to = fields.Date(
        string="Fecha Hasta",
        required=True,
        compute="_compute_date_to",
        store=True,
        readonly=False,
        precompute=True,
    )

    employee_ids = fields.Many2many(
        "hr.employee",
        string="Empleados",
    )

    allowed_employee_ids = fields.Many2many(
        "hr.employee",
        compute="_compute_allowed_employee_ids",
    )

    include_attendances = fields.Boolean(
        string="Incluir detalle de fichajes",
        compute="_compute_include_attendances",
        store=True,
        readonly=False,
        help="Añade una hoja con cada entrada y salida. "
        "Se marca sola en periodos de una semana o menos",
    )

    excel_file = fields.Binary(string="Archivo Excel", readonly=True)
    excel_filename = fields.Char(string="Nombre del archivo")

    @api.depends("period")
    @api.depends_context("uid")
    def _compute_allowed_employee_ids(self):
        for wizard in self:
            wizard.allowed_employee_ids = wizard._get_allowed_employees()

    @api.depends("period", "year", "month")
    def _compute_date_from(self):
        today = fields.Date.context_today(self)
        for wizard in self:
            if wizard.period == "month" and wizard.year and wizard.month:
                wizard.date_from = date(int(wizard.year), int(wizard.month), 1)
            elif wizard.period == "year" and wizard.year:
                wizard.date_from = date(int(wizard.year), 1, 1)
            elif wizard.period == "week":
                wizard.date_from = date_utils.start_of(
                    wizard.date_from or today, "week"
                )
            else:
                wizard.date_from = wizard.date_from or today

    @api.depends("period", "date_from")
    def _compute_date_to(self):
        for wizard in self:
            if wizard.period == "week":
                wizard.date_to = date_utils.end_of(wizard.date_from, "week")
            elif wizard.period == "month":
                wizard.date_to = date_utils.end_of(wizard.date_from, "month")
            elif wizard.period == "year":
                wizard.date_to = date_utils.end_of(wizard.date_from, "year")
            else:
                wizard.date_to = wizard.date_to or wizard.date_from

    @api.depends("date_from", "date_to")
    def _compute_include_attendances(self):
        for wizard in self:
            if wizard.date_from and wizard.date_to:
                days = (wizard.date_to - wizard.date_from).days + 1
                wizard.include_attendances = days <= 7
            else:
                wizard.include_attendances = False

    @api.onchange("date_from")
    def _onchange_date_from(self):
        if self.period == "week" and self.date_from:
            self.date_from = date_utils.start_of(self.date_from, "week")

    @api.constrains("date_from", "date_to")
    def _check_dates(self):
        for wizard in self:
            if wizard.date_from > wizard.date_to:
                raise ValidationError(
                    self.env._(
                        "[ASIS-001] La fecha 'Desde' no puede ser "
                        "posterior a la fecha 'Hasta'."
                    )
                )

    def _show_monthly(self):
        first_month = (self.date_from.year, self.date_from.month)
        last_month = (self.date_to.year, self.date_to.month)
        return self.period != "week" and first_month != last_month

    def action_export_excel(self):
        self.ensure_one()
        if not self.env.context.get("tz"):
            return self.with_context(tz=self._get_report_tz()).action_export_excel()
        attendances = self.env["hr.attendance"].search(
            self._get_attendance_domain(), order="employee_id, check_in"
        )
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {"in_memory": True, "date_1904": True})
        formats = self._get_xlsx_formats(workbook)
        telework_installed = self._telework_installed()

        weekly_data = self._get_period_data(attendances)
        summary_data = self._get_summary_data(weekly_data)
        leaves = self._get_leaves(states=("validate", "confirm", "validate1"))
        incidents = self._get_incidents(attendances)

        self._write_sheet_info(workbook, formats)
        self._write_sheet_resumen(workbook, formats, summary_data)
        self._write_sheet_semanal(workbook, formats, weekly_data)
        if self._show_monthly():
            monthly_data = self._get_period_data(attendances, "month")
            self._write_sheet_mensual(workbook, formats, monthly_data)
        self._write_sheet_ausencias(workbook, formats, leaves)
        if telework_installed:
            telework = self._get_telework()
            self._write_sheet_teletrabajo(workbook, formats, telework)
        self._write_sheet_incidencias(workbook, formats, incidents)
        if self.include_attendances:
            telework_days = self._get_telework_days() if telework_installed else None
            self._write_sheet_fichajes(workbook, formats, attendances, telework_days)

        workbook.close()

        self.excel_file = base64.b64encode(output.getvalue())
        self.excel_filename = "Informe_asistencias.xlsx"
        url = (
            f"/web/content/{self._name}/{self.id}/excel_file/"
            f"{self.excel_filename}?download=true"
        )
        return {
            "type": "ir.actions.act_url",
            "url": url,
            "target": "download",
        }
