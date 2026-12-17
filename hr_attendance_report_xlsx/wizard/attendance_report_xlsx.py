from odoo import fields, models


class AttendanceReportWizard(models.AbstractModel):
    _name = "hr.attendance.report.xlsx"
    _description = "Attendance Report Excel Writer"

    def _get_xlsx_formats(self, workbook):
        return {
            "header": workbook.add_format(
                {
                    "bold": True,
                    "bg_color": "#D9D9D9",
                    "border": 1,
                    "font_color": "#000000",
                }
            ),
            "header_dark": workbook.add_format(
                {
                    "bold": True,
                    "font_color": "#FFFFFF",
                    "bg_color": "#1F3864",
                    "border": 1,
                    "align": "center",
                    "valign": "vcenter",
                    "text_wrap": True,
                }
            ),
            "header_month": workbook.add_format(
                {
                    "bold": True,
                    "font_color": "#FFFFFF",
                    "bg_color": "#2F5597",
                    "border": 1,
                    "align": "center",
                    "valign": "vcenter",
                }
            ),
            "date": workbook.add_format({"num_format": "dd/mm/yyyy"}),
            "time": workbook.add_format({"num_format": "hh:mm"}),
            "hours": workbook.add_format({"num_format": "[h]:mm"}),
            "warning": workbook.add_format(
                {"bold": True, "font_color": "#C55A11", "border": 1}
            ),
            "title": workbook.add_format(
                {"bold": True, "font_size": 18, "font_color": "#1F3864"}
            ),
            "label": workbook.add_format({"bold": True}),
            "section": workbook.add_format(
                {"bold": True, "font_size": 12, "font_color": "#1F3864"}
            ),
            "note": workbook.add_format({"italic": True, "font_color": "#7F7F7F"}),
            "total": workbook.add_format(
                {"bold": True, "bg_color": "#D9E1F2", "border": 1}
            ),
            "total_hours": workbook.add_format(
                {
                    "bold": True,
                    "bg_color": "#D9E1F2",
                    "border": 1,
                    "num_format": "[h]:mm",
                }
            ),
            "negative": workbook.add_format({"bold": True, "font_color": "#9C0006"}),
            "positive": workbook.add_format({"bold": True, "font_color": "#006100"}),
            "subtitle": workbook.add_format({"font_color": "#595959"}),
            "cell": workbook.add_format({"border": 1}),
            "cell_hours": workbook.add_format({"border": 1, "num_format": "[h]:mm"}),
            "band": workbook.add_format({"border": 1, "bg_color": "#E7E6E6"}),
            "band_hours": workbook.add_format(
                {"border": 1, "bg_color": "#E7E6E6", "num_format": "[h]:mm"}
            ),
            "grand_total": workbook.add_format(
                {"bold": True, "border": 1, "bg_color": "#B4C6E7"}
            ),
            "grand_total_hours": workbook.add_format(
                {
                    "bold": True,
                    "border": 1,
                    "bg_color": "#B4C6E7",
                    "num_format": "[h]:mm",
                }
            ),
            "cell_date": workbook.add_format({"border": 1, "num_format": "dd/mm/yyyy"}),
            "band_date": workbook.add_format(
                {"border": 1, "bg_color": "#E7E6E6", "num_format": "dd/mm/yyyy"}
            ),
            "cell_time": workbook.add_format({"border": 1, "num_format": "hh:mm"}),
            "band_time": workbook.add_format(
                {"border": 1, "bg_color": "#E7E6E6", "num_format": "hh:mm"}
            ),
            "legend_positive": workbook.add_format(
                {
                    "bold": True,
                    "font_color": "#006100",
                    "bg_color": "#C6EFCE",
                    "border": 1,
                }
            ),
            "legend_negative": workbook.add_format(
                {
                    "bold": True,
                    "font_color": "#9C0006",
                    "bg_color": "#F8CBAD",
                    "border": 1,
                }
            ),
            "legend_warning": workbook.add_format(
                {
                    "bold": True,
                    "font_color": "#C55A11",
                    "bg_color": "#FCE4D6",
                    "border": 1,
                }
            ),
        }

    def _write_sheet_info(self, workbook, formats):
        sheet = workbook.add_worksheet("Info")
        sheet.set_column(0, 0, 20)
        sheet.set_column(1, 1, 95)

        sheet.write(0, 0, "Informe de asistencias", formats["title"])
        period_label = dict(self._fields["period"].selection)[self.period]
        employees = (
            ", ".join(self.employee_ids.mapped("name")) or "Todos los que puedes ver"
        )
        now = fields.Datetime.context_timestamp(self, fields.Datetime.now())

        period_text = (
            f"{period_label}: " f"{self.date_from:%d/%m/%Y} - {self.date_to:%d/%m/%Y}"
        )

        sheet.write(2, 0, "Filtros aplicados", formats["section"])
        rows = [
            ("Periodo", period_text),
            ("Empleados", employees),
            ("Detalle de fichajes", "Sí" if self.include_attendances else "No"),
            ("Generado el", f"{now:%d/%m/%Y %H:%M}"),
            ("Generado por", self.env.user.name),
        ]

        for row, (label, value) in enumerate(rows, start=3):
            sheet.write(row, 0, label, formats["label"])
            sheet.write(row, 1, value)

        row = 3 + len(rows) + 1

        sheet.write(row, 0, "Hojas del informe", formats["section"])

        sheets = [
            ("Resumen", "Totales del periodo por empleado y departamento"),
            ("Semanal", "Horas de cada empleado, semana a semana"),
            (
                "Ausencias",
                "Vacaciones, bajas y otras ausencias, aprobadas y pendientes",
            ),
            (
                "Incidencias",
                "Situaciones a revisar: fichajes sin salida, ausencias sin aprobar, "
                "días sin fichar y días con más de 1 h de exceso",
            ),
        ]

        if self._show_monthly():
            sheets.insert(2, ("Mensual", "Horas de cada empleado mes a mes"))

        if self._telework_installed():
            sheets.insert(
                len(sheets) - 1,
                (
                    "Teletrabajo",
                    "Días de teletrabajo de cada empleado, aprobados y solicitados",
                ),
            )

        if self.include_attendances:
            sheets.append(("Fichajes", "Cada entrada y salida registrada en Odoo"))

        for name, description in sheets:
            row += 1
            sheet.write_url(row, 0, f"internal:'{name}'!A1", string=name)
            sheet.write(row, 1, description)
        row += 1
        sheet.write(
            row,
            1,
            "En las tablas se puede filtrar con las flechas de la cabecera.",
            formats["note"],
        )

        row += 2
        sheet.write(row, 0, "Cómo se calcula", formats["section"])
        calculations = [
            (
                "Real",
                "Horas fichadas: de la entrada a la salida de cada fichaje, "
                "descontando la pausa de la comida si el fichaje la incluye.",
            ),
            (
                "Teórico",
                "Horas que debía trabajar según su horario en Odoo, "
                "sin contar festivos ni ausencias aprobadas. "
                "Si su horario tiene jornada de verano, en esas fechas se usa esa.",
            ),
            ("Ausencias", "Horas de vacaciones, bajas y otras ausencias aprobadas."),
            ("Validación", "Real − Teórico."),
        ]
        for label, description in calculations:
            row += 1
            sheet.write(row, 0, label, formats["label"])
            sheet.write(row, 1, description)

        row += 2
        sheet.write(row, 0, "Leyenda de colores", formats["section"])
        legend = [
            (
                "Positiva",
                "legend_positive",
                "En la Validación: ha trabajado más horas de las que le tocaban.",
            ),
            (
                "Negativa",
                "legend_negative",
                "En la Validación: le faltan horas por trabajar.",
            ),
            (
                "Sin salida",
                "legend_warning",
                "En Fichajes: falta la hora de salida. Hay que revisarlo en Odoo.",
            ),
        ]
        for sample, style, description in legend:
            row += 1
            sheet.write(row, 0, sample, formats[style])
            sheet.write(row, 1, description)

        sheet.hide_gridlines(2)

    def _write_sheet_resumen(self, workbook, formats, summary_data):
        sheet = workbook.add_worksheet("Resumen")
        headers = [
            "Empleado",
            "Departamento",
            "Jornada (h/día)",
            "Días laborables",
            "Días trabajados",
            "Real (h)",
            "Teórico (h)",
            "Ausencias (h)",
            "Validación (h)",
            "Sin salida",
        ]
        sheet.write(0, 0, "Resumen por empleado", formats["title"])
        sheet.write(
            1,
            0,
            "Totales del periodo agrupados por departamento · "
            "Validación = Real − Teórico",
            formats["subtitle"],
        )
        sheet.set_row(3, 30)
        for col, header in enumerate(headers):
            sheet.write(3, col, header, formats["header_dark"])

        departments = {}
        for data in summary_data:
            if data["department"] not in departments:
                departments[data["department"]] = []
            departments[data["department"]].append(data)

        row = 4
        for department, employees in departments.items():
            for index, data in enumerate(employees):
                style = "band" if index % 2 else "cell"
                self._write_summary_row(sheet, row, data, formats, style)
                row += 1
            label = f"Subtotal {department or 'Sin departamento'}"
            subtotal = self._sum_summary_rows(employees, label)
            self._write_summary_row(sheet, row, subtotal, formats, "total")
            row += 1
        total = self._sum_summary_rows(summary_data, "TOTAL GENERAL")
        self._write_summary_row(sheet, row, total, formats, "grand_total")
        for criteria, color in (("<", "negative"), (">", "positive")):
            sheet.conditional_format(
                4,
                8,
                row,
                8,
                {
                    "type": "cell",
                    "criteria": criteria,
                    "value": 0,
                    "format": formats[color],
                },
            )
        sheet.hide_gridlines(2)
        sheet.autofit()
        sheet.set_column(0, 0, 26)
        sheet.freeze_panes(4, 0)

    def _write_summary_row(self, sheet, row, data, formats, style="cell"):
        text_format = formats[style]
        hours_format = formats[f"{style}_hours"]

        sheet.write(row, 0, data["employee"], text_format)
        sheet.write(row, 1, data["department"], text_format)
        sheet.write(row, 2, data["hours_per_day"] or "", text_format)
        sheet.write_number(row, 3, data["theoretical_days"], text_format)
        sheet.write_number(row, 4, data["days"], text_format)
        sheet.write_number(row, 5, data["worked_hours"] / 24, hours_format)
        sheet.write_number(row, 6, data["theoretical_hours"] / 24, hours_format)
        sheet.write_number(row, 7, data["leave_hours"] / 24, hours_format)
        sheet.write_number(row, 8, data["validation_hours"] / 24, hours_format)
        sheet.write_number(row, 9, data["missing_checkout"], text_format)

    def _write_sheet_semanal(self, workbook, formats, weekly_data):
        sheet = workbook.add_worksheet("Semanal")
        headers = [
            "Empleado",
            "Departamento",
            "Año",
            "Semana",
            "Desde",
            "Hasta",
            "Días trabajados",
            "Real (h)",
            "Teórico (h)",
            "Ausencias (h)",
            "Validación (h)",
            "Sin salida",
        ]
        sheet.write(0, 0, "Detalle semanal", formats["title"])
        sheet.write(
            1, 0, "Por empleado y semana, de lunes a domingo", formats["subtitle"]
        )
        sheet.set_row(3, 30)
        for col, header in enumerate(headers):
            sheet.write(3, col, header, formats["header_dark"])

        style = "band"
        previous_employee = None
        for row, data in enumerate(weekly_data, start=4):
            if data["employee_id"] != previous_employee:
                style = "cell" if style == "band" else "band"
                previous_employee = data["employee_id"]
            text = formats[style]
            date = formats[f"{style}_date"]
            hours = formats[f"{style}_hours"]
            sheet.write(row, 0, data["employee"], text)
            sheet.write(row, 1, data["department"], text)
            sheet.write_number(row, 2, data["year"], text)
            sheet.write_number(row, 3, data["week"], text)
            sheet.write_datetime(row, 4, data["date_from"], date)
            sheet.write_datetime(row, 5, data["date_to"], date)
            sheet.write_number(row, 6, len(data["days"]), text)
            sheet.write_number(row, 7, data["worked_hours"] / 24, hours)
            sheet.write_number(row, 8, data["theoretical_hours"] / 24, hours)
            sheet.write_number(row, 9, data["leave_hours"] / 24, hours)
            sheet.write_number(row, 10, data["validation_hours"] / 24, hours)
            sheet.write_number(row, 11, data["missing_checkout"], text)

        last_row = 3 + len(weekly_data)
        if weekly_data:
            for criteria, color in (("<", "negative"), (">", "positive")):
                sheet.conditional_format(
                    4,
                    10,
                    last_row,
                    10,
                    {
                        "type": "cell",
                        "criteria": criteria,
                        "value": 0,
                        "format": formats[color],
                    },
                )

        sheet.hide_gridlines(2)
        sheet.autofilter(3, 0, last_row, len(headers) - 1)
        sheet.autofit()

    def _write_sheet_mensual(self, workbook, formats, monthly_data):
        sheet = workbook.add_worksheet("Mensual")
        months = sorted({(data["year"], data["month"]) for data in monthly_data})
        employees = {}
        for data in monthly_data:
            employee = data["employee_id"]
            if employee not in employees:
                employees[employee] = {}
            employees[employee][(data["year"], data["month"])] = data

        month_names = dict(self._fields["month"].selection)
        sheet.write(0, 0, "Informe mensual", formats["title"])
        sheet.write(1, 0, "Horas de cada empleado mes a mes", formats["note"])
        sheet.merge_range(3, 0, 4, 0, "Empleado", formats["header_dark"])
        sheet.merge_range(3, 1, 4, 1, "Departamento", formats["header_dark"])
        blocks = [
            (f"{month_names[str(month)]} {year}".upper(), formats["header_month"])
            for year, month in months
        ]
        blocks.append(("TOTAL PERIODO", formats["header_dark"]))
        for index, (label, header_format) in enumerate(blocks):
            col = 2 + index * 4
            sheet.merge_range(3, col, 3, col + 3, label, header_format)
            for offset, sub in enumerate(
                ["Real", "Teórico", "Ausencias", "Validación"]
            ):
                sheet.write(4, col + offset, sub, header_format)

        keys = ["worked_hours", "theoretical_hours", "leave_hours", "validation_hours"]
        grand_total = [0.0] * (len(blocks) * 4)
        row = 5
        for index, employee in enumerate(
            sorted(employees, key=lambda e: (e.department_id.name or "", e.name))
        ):
            style = "band" if index % 2 else "cell"
            text = formats[style]
            hours = formats[f"{style}_hours"]
            sheet.write(row, 0, employee.name, text)
            sheet.write(row, 1, employee.department_id.name or "", text)
            values = []
            for month in months:
                data = employees[employee].get(month, {})
                values += [data.get(key, 0.0) for key in keys]
            values += [sum(values[i::4]) for i in range(4)]
            for offset, value in enumerate(values):
                sheet.write_number(row, 2 + offset, value / 24, hours)
            grand_total = [
                total + value for total, value in zip(grand_total, values, strict=False)
            ]
            row += 1

        sheet.write(row, 0, "TOTAL", formats["total"])
        sheet.write(row, 1, "", formats["total"])
        for offset, value in enumerate(grand_total):
            sheet.write_number(row, 2 + offset, value / 24, formats["total_hours"])

        for index in range(len(blocks)):
            col = 2 + index * 4 + 3
            for criteria, color in (("<", "negative"), (">", "positive")):
                sheet.conditional_format(
                    5,
                    col,
                    row,
                    col,
                    {
                        "type": "cell",
                        "criteria": criteria,
                        "value": 0,
                        "format": formats[color],
                    },
                )

        sheet.autofilter(4, 0, row - 1, 1 + len(blocks) * 4)
        sheet.hide_gridlines(2)
        sheet.autofit()
        sheet.set_column(0, 0, 22)
        sheet.set_column(2, 1 + len(blocks) * 4, 13)
        sheet.freeze_panes(5, 2)

    def _write_sheet_ausencias(self, workbook, formats, leaves):
        sheet = workbook.add_worksheet("Ausencias")
        headers = [
            "Empleado",
            "Departamento",
            "Tipo",
            "Estado",
            "Desde",
            "Hasta",
            "Días (total)",
            "Horas (total)",
            "¿Descuenta del teórico?",
        ]
        columns = [
            {"header": h, "header_format": formats["header_dark"]} for h in headers
        ]
        columns[4]["format"] = formats["date"]
        columns[5]["format"] = formats["date"]
        columns[7]["format"] = formats["hours"]
        states = {
            "validate": "Aprobada",
            "confirm": "Pendiente",
            "validate1": "Pendiente (2ª aprobación)",
        }
        rows = []
        for leave in leaves:
            rows.append(
                [
                    leave.employee_id.name,
                    leave.department_id.name or "",
                    leave.holiday_status_id.name,
                    states[leave.state],
                    leave.request_date_from,
                    leave.request_date_to,
                    leave.number_of_days,
                    leave.number_of_hours / 24,
                    "Sí"
                    if leave.state == "validate"
                    and leave.holiday_status_id.time_type == "leave"
                    else "No",
                ]
            )

        sheet.write(0, 0, "Ausencias", formats["title"])
        sheet.write(
            1, 0, "Ausencias del periodo: aprobadas y pendientes", formats["subtitle"]
        )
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

    def _write_sheet_teletrabajo(self, workbook, formats, telework):
        sheet = workbook.add_worksheet("Teletrabajo")
        headers = ["Empleado", "Departamento", "Fecha", "Día", "Estado"]
        columns = [
            {"header": h, "header_format": formats["header_dark"]} for h in headers
        ]
        columns[2]["format"] = formats["date"]
        day_names = [
            "Lunes",
            "Martes",
            "Miércoles",
            "Jueves",
            "Viernes",
            "Sábado",
            "Domingo",
        ]
        rows = []
        for line in telework:
            rows.append(
                [
                    line["employee"],
                    line["department"],
                    line["date"],
                    day_names[line["date"].weekday()],
                    line["state"],
                ]
            )
        sheet.write(0, 0, "Teletrabajo", formats["title"])
        sheet.write(
            1,
            0,
            "Días de teletrabajo del periodo: aprobados y solicitados",
            formats["subtitle"],
        )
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

    def _write_sheet_fichajes(self, workbook, formats, attendances, telework_days):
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
        if telework_days is not None:
            headers.append("Teletrabajo")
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
            if telework_days is not None:
                telework = (attendance.employee_id.id, check_in.date()) in telework_days
                sheet.write(row, 9, "Sí" if telework else "No", text)

        last_row = 3 + len(attendances)
        if attendances:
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
