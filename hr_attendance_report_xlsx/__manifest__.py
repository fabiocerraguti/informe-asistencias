{
    "name": "Berpia-Attendance Report",
    "version": "18.0.1.0.0",
    "category": "Berpia",
    "summary": "Attendance report exported to Excel",
    "author": "Wavext-Fabio",
    "website": "https://www.wavext.io",
    "license": "OPL-1",
    "depends": ["hr_attendance", "hr_holidays"],
    "data": [
        "data/resource_calendar_data.xml",
        "security/ir.model.access.csv",
        "security/security.xml",
        "views/resource_calendar_views.xml",
        "wizard/attendance_report_wizard_views.xml",
    ],
    "uninstall_hook": "uninstall_hook",
    "application": False,
}
