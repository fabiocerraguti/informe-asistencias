from datetime import datetime, time, timedelta

import pytz

from odoo import fields, models
from odoo.tools import date_utils


class AttendanceReportWizard(models.AbstractModel):
    _name = "hr.attendance.report.data"
    _description = "Attendance Report Calculations"

    def _get_report_tz(self):
        return (
            self.env.context.get("tz")
            or self.env.user.tz
            or self.env.company.resource_calendar_id.tz
            or "UTC"
        )

    def _get_hours_per_day(self, calendar):
        normal = calendar.hours_per_day
        summer = calendar.summer_calendar_id
        if not summer:
            return normal
        total_days = (self.date_to - self.date_from).days + 1
        in_summer = [
            calendar._is_summer_day(self.date_from + timedelta(days=offset))
            for offset in range(total_days)
        ]
        if all(in_summer):
            return summer.hours_per_day
        if any(in_summer):
            return self.env._(
                "%(normal)s / %(summer)s in summer",
                normal=f"{normal:g}",
                summer=f"{summer.hours_per_day:g}",
            )
        return normal

    def _get_calculation_end(self):
        """Last day with complete data: yesterday, or the end of a past period."""
        yesterday = fields.Date.context_today(self) - timedelta(days=1)
        return min(self.date_to, yesterday)

    def _get_period_bounds(self):
        tz = pytz.timezone(self._get_report_tz())
        last_day = self._get_calculation_end()
        start = tz.localize(datetime.combine(self.date_from, time.min))
        end = tz.localize(datetime.combine(last_day + timedelta(days=1), time.min))
        return (
            start.astimezone(pytz.UTC).replace(tzinfo=None),
            end.astimezone(pytz.UTC).replace(tzinfo=None),
        )

    def _get_attendance_domain(self):
        start, end = self._get_period_bounds()
        return [
            ("check_in", ">=", start),
            ("check_in", "<", end),
            ("employee_id", "in", self._get_report_employees().ids),
        ]

    def _get_allowed_employees(self):
        user = self.env.user
        domain = [("resource_calendar_id", "!=", False)]
        if user.has_group("hr_attendance.group_hr_attendance_manager"):
            pass
        elif user.has_group("hr_attendance.group_hr_attendance_officer"):
            domain += [
                "|",
                ("user_id", "=", user.id),
                ("attendance_manager_id", "=", user.id),
            ]
        else:
            domain += [("user_id", "=", user.id)]
        employees = (
            self.env["hr.employee"].with_context(active_test=False).search(domain)
        )
        allowed = employees.filtered("active")
        archived = employees - allowed
        if archived and self.date_from and self.date_to:
            start, end = self._get_period_bounds()
            attendances = self.env["hr.attendance"].search(
                [
                    ("employee_id", "in", archived.ids),
                    ("check_in", ">=", start),
                    ("check_in", "<", end),
                ]
            )
            allowed |= attendances.employee_id
        return allowed.sorted("name")

    def _get_report_employees(self):
        allowed = self._get_allowed_employees()
        if self.employee_ids:
            return allowed & self.employee_ids
        return allowed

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

    def _get_departure_date(self, employee):
        if not self.env.user.has_group("hr.group_hr_user"):
            return False
        return employee.departure_date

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
            "date_to": min(end, self._get_calculation_end()),
            "days": set(),
            "worked_hours": 0.0,
            "missing_checkout": 0,
        }

    def _get_period_data(self, attendances, group="week"):
        weeks = {}

        employees = self._get_report_employees()
        start_dates = self._get_start_dates(employees)
        last_day = self._get_calculation_end()
        for employee in employees:
            start = date_utils.start_of(self.date_from, group)
            while start <= last_day:
                row = self._new_row(employee, start, group)
                row["date_from"] = max(row["date_from"], start_dates[employee])
                departure = self._get_departure_date(employee)
                if departure:
                    row["date_to"] = min(row["date_to"], departure)
                if row["date_from"] <= row["date_to"]:
                    weeks[(employee, start)] = row
                start = date_utils.end_of(start, group) + timedelta(days=1)

        today = fields.Date.context_today(self)
        for attendance in attendances:
            check_in = fields.Datetime.context_timestamp(self, attendance.check_in)
            start = date_utils.start_of(check_in.date(), group)
            key = (attendance.employee_id, start)

            if key not in weeks:
                weeks[key] = self._new_row(attendance.employee_id, start, group)

            data = weeks[key]
            data["days"].add(check_in.date())
            data["worked_hours"] += attendance.worked_hours
            if not attendance.check_out and check_in.date() < today:
                data["missing_checkout"] += 1

        tz = pytz.timezone(self._get_report_tz())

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
            not_worked = employees._get_leave_days_data_batch(
                start, end, domain=[("time_type", "=", "leave")]
            )
            public_holidays = employees._get_leave_days_data_batch(
                start,
                end,
                domain=[("time_type", "=", "leave"), ("holiday_id", "=", False)],
            )
            for data in rows:
                employee = data["employee_id"]
                data["theoretical_hours"] = result[employee.id]["hours"]
                data["theoretical_days"] = result[employee.id]["days"]
                data["validation_hours"] = (
                    data["worked_hours"] - data["theoretical_hours"]
                )
                data["leave_hours"] = (
                    not_worked[employee.id]["hours"]
                    - public_holidays[employee.id]["hours"]
                )
                data["leave_days"] = (
                    not_worked[employee.id]["days"]
                    - public_holidays[employee.id]["days"]
                )

        return list(weeks.values())

    def _get_summary_data(self, weekly_data):
        summary = {}
        for week in weekly_data:
            employee = week["employee_id"]
            if employee not in summary:
                summary[employee] = {
                    "employee": week["employee"],
                    "department": week["department"],
                    "hours_per_day": self._get_hours_per_day(
                        employee.resource_calendar_id
                    ),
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
        domain.append(("employee_id", "in", self._get_report_employees().ids))
        return self.env["hr.leave"].search(
            domain, order="employee_id, request_date_from"
        )

    def _telework_installed(self):
        return "berpia.wfh.calendar" in self.env

    def _search_telework(self, states):
        return self.env["berpia.wfh.calendar"].search(
            [
                ("employee_id", "in", self._get_report_employees().ids),
                ("date", ">=", self.date_from),
                ("date", "<=", self.date_to),
                ("state", "in", states),
            ],
            order="employee_id, date",
        )

    def _get_telework(self):
        if not self._telework_installed():
            return []
        states = {
            "requested": self.env._("Requested"),
            "approved": self.env._("Approved"),
        }
        days = self._search_telework(list(states))
        return [
            {
                "employee": day.employee_id.name,
                "department": day.employee_id.department_id.name or "",
                "date": day.date,
                "state": states[day.state],
            }
            for day in days
        ]

    def _get_telework_days(self):
        if not self._telework_installed():
            return set()
        days = self._search_telework(["approved"])
        return {(day.employee_id.id, day.date) for day in days}

    def _get_missing_days(self, attendances):
        last_day = self._get_calculation_end()
        if last_day < self.date_from:
            return []
        tz = pytz.timezone(self._get_report_tz())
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
            departure = self._get_departure_date(employee)
            for day, hours in work_days.get(employee.id, []):
                if (
                    hours
                    and day >= start_dates[employee]
                    and (not departure or day <= departure)
                    and (employee.id, day) not in worked_days
                ):
                    missing.append((employee, day, hours))
        return missing

    def _get_incidents(self, attendances):
        incidents = []
        today = fields.Date.context_today(self)
        for attendance in attendances:
            check_in = fields.Datetime.context_timestamp(self, attendance.check_in)
            if not attendance.check_out and check_in.date() < today:
                incidents.append(
                    {
                        "employee": attendance.employee_id.name,
                        "department": attendance.employee_id.department_id.name or "",
                        "date": check_in.date(),
                        "type": self.env._("Missing check-out"),
                        "detail": self.env._(
                            "Check-in at %(time)s with no check-out",
                            time=f"{check_in:%H:%M}",
                        ),
                    }
                )

        for leave in self._get_leaves(states=("confirm", "validate1")):
            incidents.append(
                {
                    "employee": leave.employee_id.name,
                    "department": leave.department_id.name or "",
                    "date": leave.request_date_from,
                    "type": self.env._("Pending leave"),
                    "detail": self.env._(
                        "%(leave_type)s from %(start)s to %(end)s not approved",
                        leave_type=leave.holiday_status_id.name,
                        start=f"{leave.request_date_from:%d/%m}",
                        end=f"{leave.request_date_to:%d/%m}",
                    ),
                }
            )

        for employee, day, hours in self._get_missing_days(attendances):
            incidents.append(
                {
                    "employee": employee.name,
                    "department": employee.department_id.name or "",
                    "date": day,
                    "type": self.env._("Day without check-in"),
                    "detail": self.env._(
                        "Should have worked %(hours)s h and there are no check-ins",
                        hours=f"{hours:g}",
                    ),
                }
            )

        for employee, day, _hours, extra in self._get_overtime_days(attendances):
            minutes = round(extra * 60)
            incidents.append(
                {
                    "employee": employee.name,
                    "department": employee.department_id.name or "",
                    "date": day,
                    "type": self.env._("Excess hours"),
                    "detail": self.env._(
                        "%(time)s h more than planned",
                        time=f"{minutes // 60}:{minutes % 60:02d}",
                    ),
                }
            )
        incidents.sort(key=lambda incident: (incident["employee"], incident["date"]))
        return incidents

    def _get_overtime_days(self, attendances, margin=1):
        last_day = self._get_calculation_end()
        if last_day < self.date_from:
            return []
        employees = self._get_report_employees()
        tz = pytz.timezone(self._get_report_tz())
        start = tz.localize(datetime.combine(self.date_from, time.min))
        end = tz.localize(datetime.combine(self.date_to + timedelta(days=1), time.min))
        theoretical = {}
        work_days = employees._list_work_time_per_day(start, end)
        for employee in employees:
            for day, hours in work_days.get(employee.id, []):
                theoretical[(employee, day)] = hours
        worked = {}
        for attendance in attendances:
            check_in = fields.Datetime.context_timestamp(self, attendance.check_in)
            key = (attendance.employee_id, check_in.date())
            worked[key] = worked.get(key, 0) + attendance.worked_hours
        overtime = []
        for (employee, day), hours in worked.items():
            extra = hours - theoretical.get((employee, day), 0)
            if extra > margin:
                overtime.append((employee, day, hours, extra))
        return overtime
