import base64
import io
from datetime import date, datetime, time, timedelta

import pytz

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import date_utils
from odoo.tools.misc import xlsxwriter


class AttendanceReportWizard(models.TransientModel):
    _name = "hr.attendance.report.wizard"
    _description = "Attendance Report Wizard"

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
        "y se eñegira la semana completa, de lunes a domingo. "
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

    def _get_attendance_domain(self):
        tz = pytz.timezone(self.env.user.tz or "UTC")
        start = tz.localize(datetime.combine(self.date_from, time.min))
        end = tz.localize(datetime.combine(self.date_to + timedelta(days=1), time.min))
        domain = [
            ("check_in", ">=", start.astimezone(pytz.UTC).replace(tzinfo=None)),
            ("check_in", "<=", end.astimezone(pytz.UTC).replace(tzinfo=None)),
        ]
        if self.employee_ids:
            domain.append(("employee_id", "in", self.employee_ids.ids))
        return domain

    def _show_monthly(self):
        first_month = (self.date_from.year, self.date_from.month)
        last_month = (self.date_to.year, self.date_to.month)
        return self.period != "week" and first_month != last_month

    def action_export_excel(self):
        self.ensure_one()
        attendances = self.env["hr.attendance"].search(
            self._get_attendance_domain(), order="employee_id, check_in"
        )
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {"in_memory": True, "date_1904": True})
        formats = self._get_xlsx_formats(workbook)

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
        self._write_sheet_incidencias(workbook, formats, incidents)
        if self.include_attendances:
            self._write_sheet_fichajes(workbook, formats, attendances)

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

    def _write_sheet_fichajes(self, workbook, formats, attendances):
        sheet = workbook.add_worksheet("Fichajes")
        headers = [
            "Empleado",
            "Departamento",
            "Fecha",
            "Día",
            "Semana",
            "Entrada",
            "Salida",
            "Horas",
            "Horas extra",
        ]
        sheet.write(0, 0, "Detalle de fichajes", formats["title"])
        sheet.write(1, 0, "Cada entrada y salida, día a día", formats["subtitle"])
        sheet.set_row(3, 30)
        for col, header in enumerate(headers):
            sheet.write(3, col, header, formats["header_dark"])

        style = "band"
        previous_employee = None
        day_names = [
            "Lunes",
            "Martes",
            "Miércoles",
            "Jueves",
            "Viernes",
            "Sábado",
            "Domingo",
        ]
        for row, attendance in enumerate(attendances, start=4):
            if attendance.employee_id != previous_employee:
                style = "cell" if style == "band" else "band"
                previous_employee = attendance.employee_id

            text = formats[style]
            date = formats[f"{style}_date"]
            time = formats[f"{style}_time"]
            hours = formats[f"{style}_hours"]

            check_in = fields.Datetime.context_timestamp(
                self, attendance.check_in
            ).replace(tzinfo=None)
            sheet.write(row, 0, attendance.employee_id.name, text)
            sheet.write(row, 1, attendance.employee_id.department_id.name or "", text)
            sheet.write_datetime(
                row, 2, check_in.replace(hour=0, minute=0, second=0), date
            )
            sheet.write(row, 3, day_names[check_in.weekday()], text)
            sheet.write_number(row, 4, check_in.isocalendar()[1], text)
            sheet.write_datetime(row, 5, check_in, time)
            if attendance.check_out:
                check_out = fields.Datetime.context_timestamp(
                    self, attendance.check_out
                ).replace(tzinfo=None)
                sheet.write_datetime(row, 6, check_out, time)
            else:
                sheet.write(row, 6, "Sin salida", text)
            sheet.write_number(row, 7, attendance.worked_hours / 24, hours)
            sheet.write_number(row, 8, attendance.overtime_hours / 24, hours)

        last_row = 3 + len(attendances)
        for criteria, color in (("<", "negative"), (">", "positive")):
            sheet.conditional_format(
                4,
                8,
                last_row,
                8,
                {
                    "type": "cell",
                    "criteria": criteria,
                    "value": 0,
                    "format": formats[color],
                },
            )
        sheet.conditional_format(
            4,
            0,
            last_row,
            len(headers) - 1,
            {
                "type": "formula",
                "criteria": '=$G5="Sin salida"',
                "format": formats["warning"],
            },
        )
        sheet.hide_gridlines(2)
        sheet.autofilter(3, 0, last_row, len(headers) - 1)
        sheet.autofit()
        sheet.set_column(0, 0, 22)
        sheet.freeze_panes(4, 0)

    def _get_report_employees(self):
        if self.employee_ids:
            return self.employee_ids
        return self.env["hr.employee"].search(
            [("resource_calendar_id", "!=", False)], order="name"
        )

    def _new_row(self, employee, start, group):
        end = date_utils.end_of(start, group)
        date_from = max(start, self.date_from)
        year, week, _weekday = date_from.isocalendar()
        return {
            "employee_id": employee,
            "employee": employee.name,
            "department": employee.department_id.name or "",
            "year": year if group == "week" else date_from.year,
            "week": week,
            "month": date_from.month,
            "date_from": date_from,
            "date_to": min(end, self.date_to),
            "days": set(),
            "worked_hours": 0.0,
            "missing_checkout": 0,
        }

    def _get_start_dates(self, employees):
        first_attendances = dict(
            self.env["hr.attendance"]._read_group(
                [("employee_id", "in", employees.ids)],
                ["employee_id"],
                ["check_in:min"],
            )
        )
        start_dates = {}
        for employee in employees:
            start = fields.Datetime.context_timestamp(self, employee.create_date).date()
            first_check_in = first_attendances.get(employee)
            if first_check_in:
                first_day = fields.Datetime.context_timestamp(self, first_check_in)
                start = min(start, first_day.date())
            start_dates[employee] = start
        return start_dates

    def _get_period_data(self, attendances, group="week"):
        weeks = {}

        employees = self._get_report_employees()
        start_dates = self._get_start_dates(employees)
        for employee in employees:
            start = date_utils.start_of(self.date_from, group)
            while start <= self.date_to:
                row = self._new_row(employee, start, group)
                row["date_from"] = max(row["date_from"], start_dates[employee])
                if row["date_from"] <= row["date_to"]:
                    weeks[(employee, start)] = row
                start = date_utils.end_of(start, group) + timedelta(days=1)

        for attendance in attendances:
            check_in = fields.Datetime.context_timestamp(self, attendance.check_in)
            start = date_utils.start_of(check_in.date(), group)
            key = (attendance.employee_id, start)

            if key not in weeks:
                weeks[key] = self._new_row(attendance.employee_id, start, group)

            data = weeks[key]
            data["days"].add(check_in.date())
            data["worked_hours"] += attendance.worked_hours
            if not attendance.check_out:
                data["missing_checkout"] += 1

        tz = pytz.timezone(self.env.user.tz or "UTC")

        by_week = {}

        for data in weeks.values():
            week_key = (data["date_from"], data["date_to"])
            if week_key not in by_week:
                by_week[week_key] = []
            by_week[week_key].append(data)

        for (date_from, date_to), rows in by_week.items():
            start = tz.localize(datetime.combine(date_from, time.min))
            end = tz.localize(datetime.combine(date_to + timedelta(days=1), time.min))
            employees = self.env["hr.employee"].browse(
                [data["employee_id"].id for data in rows]
            )
            result = employees._get_work_days_data_batch(start, end)
            leave = employees._get_leave_days_data_batch(
                start,
                end,
                domain=[("time_type", "=", "leave"), ("holiday_id", "!=", False)],
            )
            for data in rows:
                employee = data["employee_id"]
                data["theoretical_hours"] = result[employee.id]["hours"]
                data["theoretical_days"] = result[employee.id]["days"]
                data["validation_hours"] = (
                    data["worked_hours"] - data["theoretical_hours"]
                )
                data["leave_hours"] = leave[employee.id]["hours"]
                data["leave_days"] = leave[employee.id]["days"]

        return list(weeks.values())

    def _get_summary_data(self, weekly_data):
        summary = {}
        for week in weekly_data:
            employee = week["employee_id"]
            if employee not in summary:
                summary[employee] = {
                    "employee": week["employee"],
                    "department": week["department"],
                    "hours_per_day": employee.resource_calendar_id.hours_per_day,
                    "theoretical_days": 0,
                    "days": 0,
                    "worked_hours": 0.0,
                    "theoretical_hours": 0.0,
                    "leave_hours": 0.0,
                    "validation_hours": 0.0,
                    "missing_checkout": 0,
                }
            data = summary[employee]
            data["theoretical_days"] += week["theoretical_days"]
            data["days"] += len(week["days"])
            data["worked_hours"] += week["worked_hours"]
            data["theoretical_hours"] += week["theoretical_hours"]
            data["leave_hours"] += week["leave_hours"]
            data["validation_hours"] += week["validation_hours"]
            data["missing_checkout"] += week["missing_checkout"]

        return sorted(
            summary.values(), key=lambda data: (data["department"], data["employee"])
        )

    def _sum_summary_rows(self, rows, label):
        total = {
            "employee": label,
            "department": "",
            "hours_per_day": "",
            "theoretical_days": 0,
            "days": 0,
            "worked_hours": 0.0,
            "theoretical_hours": 0.0,
            "leave_hours": 0.0,
            "validation_hours": 0.0,
            "missing_checkout": 0,
        }
        for data in rows:
            total["theoretical_days"] += data["theoretical_days"]
            total["days"] += data["days"]
            total["worked_hours"] += data["worked_hours"]
            total["theoretical_hours"] += data["theoretical_hours"]
            total["leave_hours"] += data["leave_hours"]
            total["validation_hours"] += data["validation_hours"]
            total["missing_checkout"] += data["missing_checkout"]
        return total

    def _get_leaves(self, states=("validate",)):
        domain = [
            ("state", "in", states),
            ("request_date_from", "<=", self.date_to),
            ("request_date_to", ">=", self.date_from),
        ]
        if self.employee_ids:
            domain.append(("employee_id", "in", self.employee_ids.ids))
        return self.env["hr.leave"].search(
            domain, order="employee_id, request_date_from"
        )

    def _get_missing_days(self, attendances):
        yesterday = fields.Date.context_today(self) - timedelta(days=1)
        last_day = min(self.date_to, yesterday)
        if last_day < self.date_from:
            return []
        tz = pytz.timezone(self.env.user.tz or "UTC")
        start = tz.localize(datetime.combine(self.date_from, time.min))
        end = tz.localize(datetime.combine(last_day + timedelta(days=1), time.min))
        employees = self._get_report_employees()
        start_dates = self._get_start_dates(employees)
        work_days = employees._list_work_time_per_day(start, end)
        worked_days = set()
        for attendance in attendances:
            check_in = fields.Datetime.context_timestamp(self, attendance.check_in)
            worked_days.add((attendance.employee_id.id, check_in.date()))
        missing = []
        for employee in employees:
            for day, hours in work_days.get(employee.id, []):
                if (
                    hours
                    and day >= start_dates[employee]
                    and (employee.id, day) not in worked_days
                ):
                    missing.append((employee, day, hours))
        return missing

    def _get_incidents(self, attendances):
        incidents = []
        for attendance in attendances:
            if not attendance.check_out:
                check_in = fields.Datetime.context_timestamp(self, attendance.check_in)
                incidents.append(
                    {
                        "employee": attendance.employee_id.name,
                        "department": attendance.employee_id.department_id.name or "",
                        "date": check_in.date(),
                        "type": "Fichaje sin salida",
                        "detail": f"Entrada a las {check_in:%H:%M} sin salida",
                    }
                )

        for leave in self._get_leaves(states=("confirm", "validate1")):
            incidents.append(
                {
                    "employee": leave.employee_id.name,
                    "department": leave.department_id.name or "",
                    "date": leave.request_date_from,
                    "type": "Ausencia pendiente",
                    "detail": f"{leave.holiday_status_id.name} del "
                    f"{leave.request_date_from:%d/%m} al "
                    f"{leave.request_date_to:%d/%m} sin aprobar",
                }
            )

        for employee, day, hours in self._get_missing_days(attendances):
            incidents.append(
                {
                    "employee": employee.name,
                    "department": employee.department_id.name or "",
                    "date": day,
                    "type": "Día sin fichar",
                    "detail": f"Debía trabajar {hours:g} h y no hay fichajes",
                }
            )
        incidents.sort(key=lambda incident: (incident["employee"], incident["date"]))
        return incidents

    def _write_sheet_incidencias(self, workbook, formats, incidents):
        sheet = workbook.add_worksheet("Incidencias")
        headers = ["Empleado", "Departamento", "Fecha", "Tipo", "Detalle"]
        columns = [
            {"header": h, "header_format": formats["header_dark"]} for h in headers
        ]
        columns[2]["format"] = formats["date"]
        rows = []
        for incident in incidents:
            rows.append(
                [
                    incident["employee"],
                    incident["department"],
                    incident["date"],
                    incident["type"],
                    incident["detail"],
                ]
            )
        sheet.write(0, 0, "Incidencias", formats["title"])
        sheet.write(1, 0, "Situaciones a revisar en el periodo", formats["subtitle"])
        sheet.set_row(3, 30)
        sheet.add_table(
            3,
            0,
            3 + max(len(rows), 1),
            len(headers) - 1,
            {"data": rows, "style": "Table Style Light 1", "columns": columns},
        )

        sheet.hide_gridlines(2)
        sheet.autofit()
        sheet.set_column(0, 0, 22)
        sheet.freeze_panes(4, 0)
