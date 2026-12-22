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
        _ = self.env._
        sheet = workbook.add_worksheet("Info")
        sheet.set_column(0, 0, 20)
        sheet.set_column(1, 1, 95)

        sheet.write(0, 0, _("Attendance report"), formats["title"])
        period_label = dict(self._fields["period"]._description_selection(self.env))[
            self.period
        ]
        employees = ", ".join(self.employee_ids.mapped("name")) or _(
            "All the employees you can see"
        )
        now = fields.Datetime.context_timestamp(self, fields.Datetime.now())

        period_text = (
            f"{period_label}: " f"{self.date_from:%d/%m/%Y} - {self.date_to:%d/%m/%Y}"
        )

        last_day = self._get_calculation_end()
        if last_day < self.date_from:
            calculated_until = _("Nothing yet: the period has not started")
        else:
            calculated_until = f"{last_day:%d/%m/%Y}"

        sheet.write(2, 0, _("Applied filters"), formats["section"])
        rows = [
            (_("Period"), period_text),
            (_("Calculated until"), calculated_until),
            (_("Employees"), employees),
            (
                _("Attendance details"),
                _("Yes") if self.include_attendances else _("No"),
            ),
            (_("Generated on"), f"{now:%d/%m/%Y %H:%M}"),
            (_("Generated by"), self.env.user.name),
        ]

        for row, (label, value) in enumerate(rows, start=3):
            sheet.write(row, 0, label, formats["label"])
            sheet.write(row, 1, value)

        row = 3 + len(rows) + 1

        sheet.write(row, 0, _("Report sheets"), formats["section"])

        sheets = [
            (_("Summary"), _("Period totals by employee and department")),
            (_("Weekly"), _("Hours of each employee, week by week")),
            (
                _("Leaves"),
                _("Holidays, sick leaves and other leaves, approved and pending"),
            ),
            (
                _("Incidents"),
                _(
                    "Things to review: missing check-outs, leaves not approved, "
                    "days without check-in and days with more than 1 h of overtime"
                ),
            ),
        ]

        if self._show_monthly():
            sheets.insert(
                2, (_("Monthly"), _("Hours of each employee, month by month"))
            )

        if self._telework_installed():
            sheets.insert(
                len(sheets) - 1,
                (
                    _("Telework"),
                    _("Telework days of each employee, approved and requested"),
                ),
            )

        if self.include_attendances:
            sheets.append(
                (_("Attendances"), _("Every check-in and check-out recorded in Odoo"))
            )

        for name, description in sheets:
            row += 1
            sheet.write_url(row, 0, f"internal:'{name}'!A1", string=name)
            sheet.write(row, 1, description)
        row += 1
        sheet.write(
            row,
            1,
            _("You can filter the tables with the arrows in the header."),
            formats["note"],
        )

        row += 2
        sheet.write(row, 0, _("How it is calculated"), formats["section"])
        calculations = [
            (
                _("Real"),
                _(
                    "Checked hours: from check-in to check-out of each attendance, "
                    "minus the lunch break if the attendance includes it."
                ),
            ),
            (
                _("Expected"),
                _(
                    "Hours to work according to the employee's schedule in Odoo, "
                    "without public holidays or approved leaves. "
                    "If the schedule has summer hours, they are used on those dates."
                ),
            ),
            (
                _("Leaves"),
                _("Hours of holidays, sick leaves and other approved leaves."),
            ),
            (_("Balance"), _("Real − Expected.")),
        ]
        for label, description in calculations:
            row += 1
            sheet.write(row, 0, label, formats["label"])
            sheet.write(row, 1, description)

        row += 2
        sheet.write(row, 0, _("Colour legend"), formats["section"])
        legend = [
            (
                _("Positive"),
                "legend_positive",
                _("In Balance: worked more hours than expected."),
            ),
            (
                _("Negative"),
                "legend_negative",
                _("In Balance: some hours are missing."),
            ),
            (
                _("No check-out"),
                "legend_warning",
                _("In Attendances: the check-out time is missing. Review it in Odoo."),
            ),
        ]
        for sample, style, description in legend:
            row += 1
            sheet.write(row, 0, sample, formats[style])
            sheet.write(row, 1, description)

        sheet.hide_gridlines(2)

    def _write_sheet_summary(self, workbook, formats, summary_data):
        _ = self.env._
        sheet = workbook.add_worksheet(_("Summary"))
        headers = [
            _("Employee"),
            _("Department"),
            _("Working day (h/day)"),
            _("Working days"),
            _("Days worked"),
            _("Real (h)"),
            _("Expected (h)"),
            _("Leaves (h)"),
            _("Balance (h)"),
            _("No check-out"),
        ]
        sheet.write(0, 0, _(_("Summary by employee")), formats["title"])
        sheet.write(
            1,
            0,
            _("Period totals grouped by department · Balance = Real − Expected"),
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
            label = _(
                "Subtotal %(department)s",
                department=department or _("No department"),
            )
            subtotal = self._sum_summary_rows(employees, label)
            self._write_summary_row(sheet, row, subtotal, formats, "total")
            row += 1
        total = self._sum_summary_rows(summary_data, _("GRAND TOTAL"))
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

    def _write_sheet_weekly(self, workbook, formats, weekly_data):
        _ = self.env._
        sheet = workbook.add_worksheet(_("Weekly"))
        headers = [
            _("Employee"),
            _("Department"),
            _("Year"),
            _("Week"),
            _("From"),
            _("To"),
            _("Days worked"),
            _("Real (h)"),
            _("Expected (h)"),
            _("Leaves (h)"),
            _("Balance (h)"),
            _("No check-out"),
        ]
        sheet.write(0, 0, _("Weekly detail"), formats["title"])
        sheet.write(
            1, 0, _("By employee and week, Monday to Sunday"), formats["subtitle"]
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

    def _write_sheet_monthly(self, workbook, formats, monthly_data):
        _ = self.env._
        sheet = workbook.add_worksheet(_("Monthly"))
        months = sorted({(data["year"], data["month"]) for data in monthly_data})
        employees = {}
        for data in monthly_data:
            employee = data["employee_id"]
            if employee not in employees:
                employees[employee] = {}
            employees[employee][(data["year"], data["month"])] = data

        month_names = dict(self._fields["month"]._description_selection(self.env))
        sheet.write(0, 0, _("Monthly report"), formats["title"])
        sheet.write(1, 0, _("Hours of each employee, month by month"), formats["note"])
        sheet.merge_range(3, 0, 4, 0, _("Employee"), formats["header_dark"])
        sheet.merge_range(3, 1, 4, 1, _("Department"), formats["header_dark"])
        blocks = [
            (f"{month_names[str(month)]} {year}".upper(), formats["header_month"])
            for year, month in months
        ]
        blocks.append((_("PERIOD TOTAL"), formats["header_dark"]))
        for index, (label, header_format) in enumerate(blocks):
            col = 2 + index * 4
            sheet.merge_range(3, col, 3, col + 3, label, header_format)
            for offset, sub in enumerate(
                [_("Real"), _("Expected"), _("Leaves"), _("Balance")]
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

        sheet.write(row, 0, _("TOTAL"), formats["total"])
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

    def _write_sheet_leaves(self, workbook, formats, leaves):
        _ = self.env._
        sheet = workbook.add_worksheet(_("Leaves"))
        headers = [
            _("Employee"),
            _("Department"),
            _("Type"),
            _("Status"),
            _("From"),
            _("To"),
            _("Days (total)"),
            _("Hours (total)"),
            _("Deducted from expected?"),
        ]
        columns = [
            {"header": h, "header_format": formats["header_dark"]} for h in headers
        ]
        columns[4]["format"] = formats["date"]
        columns[5]["format"] = formats["date"]
        columns[7]["format"] = formats["hours"]
        states = {
            "validate": _("Approved"),
            "confirm": _("Pending"),
            "validate1": _("Pending (2nd approval)"),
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
                    _("Yes")
                    if leave.state == "validate"
                    and leave.holiday_status_id.time_type == "leave"
                    else _("No"),
                ]
            )

        sheet.write(0, 0, _("Leaves"), formats["title"])
        sheet.write(
            1, 0, _("Leaves in the period: approved and pending"), formats["subtitle"]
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

    def _write_sheet_telework(self, workbook, formats, telework):
        _ = self.env._
        sheet = workbook.add_worksheet(_("Telework"))
        headers = [_("Employee"), _("Department"), _("Date"), _("Day"), _("Status")]
        columns = [
            {"header": h, "header_format": formats["header_dark"]} for h in headers
        ]
        columns[2]["format"] = formats["date"]
        day_names = [
            _("Monday"),
            _("Tuesday"),
            _("Wednesday"),
            _("Thursday"),
            _("Friday"),
            _("Saturday"),
            _("Sunday"),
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
        sheet.write(0, 0, _("Telework"), formats["title"])
        sheet.write(
            1,
            0,
            _("Telework days in the period: approved and requested"),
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

    def _write_sheet_incidents(self, workbook, formats, incidents):
        _ = self.env._
        sheet = workbook.add_worksheet(_("Incidents"))
        headers = [_("Employee"), _("Department"), _("Date"), _("Type"), _("Detail")]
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
        sheet.write(0, 0, _("Incidents"), formats["title"])
        sheet.write(1, 0, _("Things to review in the period"), formats["subtitle"])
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

    def _write_sheet_attendances(self, workbook, formats, attendances, telework_days):
        _ = self.env._
        no_checkout = _("No check-out")
        sheet = workbook.add_worksheet(_("Attendances"))
        headers = [
            _("Employee"),
            _("Department"),
            _("Date"),
            _("Day"),
            _("Week"),
            _("Check-in"),
            _("Check-out"),
            _("Hours"),
            _("Overtime"),
        ]
        if telework_days is not None:
            headers.append(_("Telework"))
        sheet.write(0, 0, _("Attendance detail"), formats["title"])
        sheet.write(
            1, 0, _("Every check-in and check-out, day by day"), formats["subtitle"]
        )
        sheet.set_row(3, 30)
        for col, header in enumerate(headers):
            sheet.write(3, col, header, formats["header_dark"])

        style = "band"
        previous_employee = None
        day_names = [
            _("Monday"),
            _("Tuesday"),
            _("Wednesday"),
            _("Thursday"),
            _("Friday"),
            _("Saturday"),
            _("Sunday"),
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
                sheet.write(row, 6, no_checkout, text)
            sheet.write_number(row, 7, attendance.worked_hours / 24, hours)
            sheet.write_number(row, 8, attendance.overtime_hours / 24, hours)
            if telework_days is not None:
                telework = (attendance.employee_id.id, check_in.date()) in telework_days
                sheet.write(row, 9, _("Yes") if telework else _("No"), text)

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
                    "criteria": f'=$G5="{no_checkout}"',
                    "format": formats["warning"],
                },
            )
        sheet.hide_gridlines(2)
        sheet.autofilter(3, 0, last_row, len(headers) - 1)
        sheet.autofit()
        sheet.set_column(0, 0, 22)
        sheet.freeze_panes(4, 0)
