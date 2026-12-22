===================================
Attendance report to Excel
===================================

Wizard that exports an attendance report per employee to Excel: worked hours,
expected hours according to the schedule, leaves and incidents.

Usage
=====

#. Go to **Attendances → Attendance Excel Report**.
#. Choose the period: week, month, year or custom dates.
#. Choose the employees (if left empty, every employee the user can see is included).
#. Tick **Include attendance details** to get the sheet with every attendance.
#. Click **Export to Excel**.

The wizard and the Excel are shown in the user's language. The Spanish
translation is in ``i18n/es.po``.

Excel sheets
============

* **Info**: applied filters, links to the sheets, how it is calculated and colour legend.
* **Summary**: totals per employee, grouped by department.
* **Weekly**: detail per employee and week (Monday to Sunday).
* **Monthly**: detail per employee and month. Only shown if the period covers more
  than one month.
* **Leaves**: leaves in the period, approved and pending.
* **Telework**: telework days in the period, approved and requested.
  Rejected and draft days are not shown.
* **Incidents**: missing check-outs, leaves pending approval, days without check-in
  and days with more than 1 h over the schedule.
* **Attendances**: every check-in and check-out. Only shown if *Include attendance
  details* is ticked. The *Telework* column shows whether the employee had approved
  telework that day.

How it is calculated
====================

* **Real**: checked hours. Odoo deducts the lunch break if the attendance includes it.
* **Expected**: hours the employee had to work according to their schedule, without
  public holidays or approved leaves.
* **Leaves**: hours of approved leaves. Pending leaves are not deducted.
* **Balance**: Real − Expected.

Days before the employee's start date are not counted. The start date is the
earliest between their creation in Odoo and their first attendance.

Everything is calculated **until yesterday**, or until the last day of the period
if it has already ended: today is not over yet. The *Calculated until* row of the
Info sheet shows that day. The **Leaves** and **Telework** sheets keep the whole
period, so planned days can be seen in advance.

Permissions
===========

Any internal user can export the report, but each one only sees the employees that
match their role in Attendances:

* **Attendance administrator**: every employee.
* **Officer**: themselves and the employees that have them as *Attendance* approver
  on their form (*Work Information → Approvers*).
* **Other users**: only themselves.

The module makes the **Attendances** app visible to every internal user. Employees
without a role also see *Overview*, *Management* and *Reporting*, only with their
own attendances and read only: Odoo does not let them create, change or delete
them. *Kiosk Mode* and *Configuration* stay for administrators. Uninstalling the
module hides these menus from them again.

The employee dropdown of the wizard only offers the allowed employees. The data
(attendances, leaves…) is read respecting each user's permissions in Odoo.

Configuration
=============

Schedules
---------

The expected hours come from the schedule assigned to each employee
(employee form → *Work Information* → *Working Hours*):

* Each employee can have their own schedule (20 h, 40 h…), with different hours each day.
  Days without hours in the schedule do not count as working days.
* Public holidays are set up as public time off of the schedule.

Summer hours
------------

When the module is installed, an *Intensive* schedule is created, Monday to Friday
from 8:00 to 15:00. To use it:

#. Open the normal schedule (*Employees → Configuration → Working Schedules*).
#. In the **Summer hours** block, choose *Intensive* in **Summer schedule**.
#. Check the dates (by default, from 1 July to 31 August).

The dates have no year, so they apply automatically every year. Each schedule can
have its own summer schedule, or none. The change affects every Odoo calculation
that uses that schedule, not only the report.

The *Intensive* schedule is data, so its name is not translated by ``i18n/es.po``.
It can be renamed from Odoo.

Telework
--------

Telework days are read from the telework calendar of the ``berpia_wfh`` module.
That calendar already includes each employee's fixed days, day swaps and extra
requested days.

The ``berpia_wfh`` module is optional. If it is installed, the Excel includes the
*Telework* sheet and the *Telework* column in *Attendances*. If it is not, the
report works the same, without that sheet or column.

The report only reads that data and respects the access rules of ``berpia_wfh``.
So, besides the report's own permissions, each user needs the following to see
telework:

* **Employee**: sees their own telework. Nothing else is needed.
* **Officer**: sees the telework of the employees whose form has them as
  **Manager** (*Employees → employee form → Manager*). The *Coach* field does not
  count, and neither does being the *Attendance* approver. If the Manager and the
  *Attendance* approver are not the same person, the officer will see the
  employee's attendances but not their telework, and the *Telework* column in
  *Attendances* will show *No*.
* **Administrator**: to see everyone's telework, they need the **Administrator**
  group of *Teletrabajo*, in *Settings → Users → user → Access Rights →
  Teletrabajo*. Setting the *admin* role in the user's *Teletrabajo-Wavext* tab is
  not enough: that field does not give the group.

Special cases
=============

* **Today's attendance without check-out**: it does not count as *Missing
  check-out*, because the employee may still be working. If it still has no
  check-out the next day, it does.
* **Archived employees**: they appear if they have attendances in the period.
  Their expected hours and days without check-in are counted up to their
  *departure date*.
* **Leaves that start before or end after the period**: in the Leaves sheet,
  *Days (total)* and *Hours (total)* are those of the whole leave. The Summary
  only counts the part inside the period.
* **Time zone**: hours are calculated with the user's time zone; if they have
  none, with the company schedule's one.
* **Weeks at the turn of the year**: the *Year* and *Week* columns follow ISO
  numbering. For example, in the 2025 report the last row shows as *Year 2026,
  Week 1*, because that week (29/12 to 4/1) has more days in 2026. The data of
  that row only counts from 29/12 to 31/12, as *From* and *To* show.

Known limitations
=================

* Odoo only keeps the employee's current schedule. If it is changed, previous
  periods are also calculated with the new schedule.
* The *Overtime* column of the Attendances sheet is the value Odoo stores when
  checking in, calculated with the schedule at that moment.
* Employees without an assigned schedule are not included in the report.
* If an employee is archived without a *departure date*, their expected hours are
  counted for the whole period.
* The officer only sees the leaves of the employees for whom they are the *Time
  Off* approver, because of Odoo's access rules.
* Only HR users can read the *departure date*. For other users, the expected hours
  of an employee who has left are counted for the whole period.

Tests
=====

The tests are in ``tests/`` and check:

* **Periods and dates**: months, year, when the Monthly sheet is shown and date
  validation.
* **Calculations**: expected, real, leaves, public holidays, start date, 20 h
  schedule, summer hours (also the *Working day* column), weeks starting midway,
  Summary totals and months. Also that the current period is only calculated until
  yesterday and that a period that has not started has no rows.
* **Export**: a period of several months generates the whole Excel with every sheet.
* **Incidents**: the four types, the cases where they must not appear, today's
  open attendance and the days after the departure date.
* **Permissions**: which employees and leaves each kind of user sees, that a not
  allowed employee passed by hand is left out, archived employees, the default
  time zone, which Attendances menus an employee without a role sees and that
  uninstalling restores them.
* **Telework**: which states appear in the sheet, the Attendances column and that
  each employee only sees their own. These tests are skipped if ``berpia_wfh`` is
  not installed.
