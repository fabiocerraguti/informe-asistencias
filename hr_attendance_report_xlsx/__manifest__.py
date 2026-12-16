{
    "name": "Informe Asistencias",
    "version": "18.0.1.0.0",
    "category": "Berpia",
    "summary": "Informe de Asistencias en Excel",
    "author": "Wavext-Fabio",
    "website": "https://www.wavext.io",
    "license": "OPL-1",
    "depends": ["hr_attendance", "hr_holidays", "berpia_wfh"],
    "data": [
        "data/resource_calendar_data.xml",
        "security/ir.model.access.csv",
        "views/resource_calendar_views.xml",
        "wizard/attendance_report_wizard_views.xml",
    ],
    "application": False,
}
