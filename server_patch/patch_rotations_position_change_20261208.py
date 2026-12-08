from datetime import datetime
import os
from pathlib import Path
import shutil


PATH = Path(os.environ.get(
    "ROTATIONS_PATH",
    "/EkoSfera_TimeWork_bot/router/rotations.py",
))
BACKUP = PATH.with_name("rotations.py.bak_20261208_position_change")


def replace_once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"СТОП: блок {label} найден {count} раз вместо 1")
    return text.replace(old, new, 1)


text = PATH.read_text(encoding="utf-8")

if "position_change_date: str = \"\"" in text:
    print("Патч уже установлен, повторных изменений нет")
    raise SystemExit(0)

updated = replace_once(
    text,
    '''    employee_name: Optional[str] = None
    branch_id: Optional[str] = None
''',
    '''    employee_name: Optional[str] = None
    position: Optional[str] = None
    position_change_date: str = ""
    branch_id: Optional[str] = None
''',
    "модели запроса",
)

updated = replace_once(
    updated,
    '''        "employee_name": rotation.get("employee_name", ""),
        "position": rotation.get("position", ""),
        "branch_id": str(rotation.get("branch_id", "")),
''',
    '''        "employee_name": rotation.get("employee_name", ""),
        "position": rotation.get("position", ""),
        "position_change_date": format_date(rotation.get("position_change_date")),
        "position_change_date_display": format_display_date(rotation.get("position_change_date")),
        "branch_id": str(rotation.get("branch_id", "")),
''',
    "выдачи данных в панель",
)

edit_start = updated.index('@router.post("/rotation/{rotation_id}/edit")')
edit_end = updated.index('@router.post("/rotation/{rotation_id}/close")', edit_start)
before = updated[:edit_start]
edit_block = updated[edit_start:edit_end]
after = updated[edit_end:]

edit_block = replace_once(
    edit_block,
    '''    if not employee_name:
        return {"success": False, "message": "Укажите ФИО сотрудника."}

    if rotation.get("status") == "open":
''',
    '''    if not employee_name:
        return {"success": False, "message": "Укажите ФИО сотрудника."}

    position = (
        normalize_name(data.position)
        if data.position is not None
        else normalize_name(rotation.get("position"))
    )
    if not position:
        return {"success": False, "message": "Укажите должность сотрудника."}

    position_changed = position.casefold() != normalize_name(rotation.get("position")).casefold()
    position_change_date = parse_date(data.position_change_date)
    if position_changed and not position_change_date:
        return {"success": False, "message": "Укажите дату изменения должности."}

    if rotation.get("status") == "open":
''',
    "проверки должности",
)

edit_block = replace_once(
    edit_block,
    '''        "employee_id": rotation.get("employee_id", ""),
        "employee_name": rotation.get("employee_name", ""),
        "branch_id": rotation.get("branch_id", ""),
''',
    '''        "employee_id": rotation.get("employee_id", ""),
        "employee_name": rotation.get("employee_name", ""),
        "position": rotation.get("position", ""),
        "position_change_date": rotation.get("position_change_date", ""),
        "changed_to_position": position,
        "change_effective_date": (
            position_change_date.strftime("%Y-%m-%d")
            if position_change_date
            else rotation.get("position_change_date", "")
        ),
        "branch_id": rotation.get("branch_id", ""),
''',
    "истории изменений",
)

edit_block = replace_once(
    edit_block,
    '''    update_fields = {
        "employee_name": employee_name,
        "branch_id": str(branch.get("code", "")),
''',
    '''    update_fields = {
        "employee_name": employee_name,
        "position": position,
        "branch_id": str(branch.get("code", "")),
''',
    "сохранения должности",
)

edit_block = replace_once(
    edit_block,
    '''        "edited_by": hr_user.get("name") or hr_user.get("tg") or "HR",
    }
    if employee_name.casefold() != normalize_name(rotation.get("employee_name")).casefold():
''',
    '''        "edited_by": hr_user.get("name") or hr_user.get("tg") or "HR",
    }
    if position_change_date:
        update_fields["position_change_date"] = position_change_date.strftime("%Y-%m-%d")
    if employee_name.casefold() != normalize_name(rotation.get("employee_name")).casefold():
''',
    "сохранения даты изменения должности",
)

updated = before + edit_block + after

shutil.copy2(PATH, BACKUP)
PATH.write_text(updated, encoding="utf-8")

print("BACKEND ОБНОВЛЕН")
print("Резервная копия:", BACKUP)
print("Время установки:", datetime.now().isoformat(timespec="seconds"))
