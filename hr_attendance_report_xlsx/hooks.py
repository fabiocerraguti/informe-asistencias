def uninstall_hook(env):
    """Hide the Attendances app again from employees without a role."""
    menu = env.ref("hr_attendance.menu_hr_attendance_root", raise_if_not_found=False)
    if menu:
        menu.write({"groups_id": [(3, env.ref("base.group_user").id)]})
