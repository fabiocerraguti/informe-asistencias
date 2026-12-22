EMPLOYEE_MENUS = [
    "hr_attendance.menu_hr_attendance_view_attendances",
    "hr_attendance.menu_hr_attendance_view_attendances_management",
    "hr_attendance.menu_hr_attendance_reporting",
]


def uninstall_hook(env):
    """Hide the Attendances app again from employees without a role."""
    own_reader = env.ref(
        "hr_attendance.group_hr_attendance_own_reader", raise_if_not_found=False
    )
    if own_reader:
        for xml_id in EMPLOYEE_MENUS:
            menu = env.ref(xml_id, raise_if_not_found=False)
            if menu:
                menu.write({"groups_id": [(3, own_reader.id)]})
    menu = env.ref("hr_attendance.menu_hr_attendance_root", raise_if_not_found=False)
    if menu:
        menu.write({"groups_id": [(3, env.ref("base.group_user").id)]})
