import json
from pathlib import Path
from typing import Dict, Any
from datetime import datetime, date

DATA_PATH = Path("data.json")
DATE_TYPE = "%Y-%m-%d"


def is_valid_date(date_string: str) -> bool:
    try:
        datetime.strptime(date_string, DATE_TYPE)
        return True
    except (TypeError, ValueError):
        return False


def load_from_file() -> Dict[str, Any]:
    if not DATA_PATH.exists():
        return {"users": []}
    try:
        text = DATA_PATH.read_text(encoding="utf-8").strip()
        if not text:
            return {"users": []}
        data = json.loads(text)
        if not isinstance(data, dict) or "users" not in data or not isinstance(data["users"], list):
            return {"users": []}
        return data
    except (json.JSONDecodeError, OSError):
        return {"users": []}


def save_to_file(data: Dict[str, Any]) -> None:
    DATA_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=4),
        encoding="utf-8"
    )


def find_user_or_add_user(data: Dict[str, Any], name: str) -> Dict[str, Any]:
    name = (name or "").strip()
    if not name:
        raise ValueError("User name cannot be empty.")
    for user in data.get("users", []):
        if user.get("name") == name:
            return user
    new_user = {"name": name, "tasks": []}
    data.setdefault("users", []).append(new_user)
    save_to_file(data)
    return new_user


def add_task(data: Dict[str, Any], user: Dict[str, Any], title: str, deadline_str: str) -> bool:
    user.setdefault("tasks", [])
    if not is_valid_date(deadline_str):
        print("Invalid date format. Use YYYY-MM-DD.")
        return False
    task = {"title": title or "(no title)", "deadline": deadline_str, "done": False}
    user["tasks"].append(task)
    save_to_file(data)
    print("Task added.")
    return True


def _today() -> date:
    return datetime.today().date()


def list_tasks(user: Dict[str, Any]) -> None:
    tasks = user.get("tasks", [])
    if not tasks:
        print("No task")
        return

    today = _today()
    for i, task in enumerate(tasks, start=1):
        title = task.get("title", "(no title)")
        dl_raw = task.get("deadline", "N/A")
        try:
            dl = datetime.strptime(dl_raw, DATE_TYPE).date()
            if task.get("done"):
                status = "✔ Completed"
            elif dl < today:
                status = "⚠ Overdue"
            elif (dl - today).days <= 3:
                status = "⏳ Soon (≤3 days)"
            else:
                status = "Open"
            dl_str = dl.isoformat()
        except (TypeError, ValueError):
            status = "❓ Invalid deadline"
            dl_str = dl_raw
        print(f"{i}. [{status}] {title} ({dl_str})")


def _valid_task_index(user: Dict[str, Any], index: int) -> bool:
    return isinstance(index, int) and 1 <= index <= len(user.get("tasks", []))


def complete_a_task(data: Dict[str, Any], user: Dict[str, Any], index: int) -> None:
    if not _valid_task_index(user, index):
        print("Please select a valid task index")
        return
    user["tasks"][index - 1]["done"] = True
    save_to_file(data)
    print(f"Task {index} marked as completed.")


def remove_a_task(data: Dict[str, Any], user: Dict[str, Any], index: int) -> None:
    if not _valid_task_index(user, index):
        print("Please select a valid task index")
        return
    removed = user["tasks"].pop(index - 1)
    save_to_file(data)
    print(f"Removed: {removed.get('title', '(no title)')}")


def overdue_report(user: Dict[str, Any]) -> None:
    today = _today()
    overdue_tasks = []
    invalid_deadlines = []
    for task in user.get("tasks", []):
        if task.get("done"):
            continue
        try:
            dl = datetime.strptime(task.get("deadline", ""), DATE_TYPE).date()
            if dl < today:
                overdue_tasks.append(task)
        except (TypeError, ValueError):
            invalid_deadlines.append(task)

    if not overdue_tasks and not invalid_deadlines:
        print("No overdue tasks.")
        return

    if overdue_tasks:
        print("Overdue Tasks:")
        for task in overdue_tasks:
            print(f"- {task.get('title','(no title)')} (Deadline: {task.get('deadline')})")

    if invalid_deadlines:
        print("Tasks with invalid deadline:")
        for task in invalid_deadlines:
            print(f"- {task.get('title','(no title)')} (Deadline: {task.get('deadline','N/A')})")


def read_int(prompt: str) -> int | None:
    try:
        return int(input(prompt).strip())
    except (ValueError, EOFError, KeyboardInterrupt):
        print("Invalid input.")
        return None


def main():
    data = load_from_file()
    try:
        username = input("Username: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye.")
        return

    try:
        active_user = find_user_or_add_user(data, username)
    except ValueError as e:
        print(e)
        return

    while True:
        print("\n1.Add Task  2.List Tasks  3.Complete Task  4.Remove Task  5.Overdue Report  6.Switch User  7.Exit")
        choice = read_int("Please Make a Choice: ")
        if choice is None:
            continue

        if choice == 1:
            title = input("Task Title: ").strip()
            while True:
                deadline = input("Deadline (YYYY-MM-DD): ").strip()
                if is_valid_date(deadline):
                    break
                print("Invalid date format. Use YYYY-MM-DD.")
            add_task(data, active_user, title, deadline)

        elif choice == 2:
            list_tasks(active_user)

        elif choice == 3:
            list_tasks(active_user)
            idx = read_int("Please enter the number of the task to be completed: ")
            if idx is not None:
                complete_a_task(data, active_user, idx)

        elif choice == 4:
            list_tasks(active_user)
            idx = read_int("Please enter the number of the task to be removed: ")
            if idx is not None:
                remove_a_task(data, active_user, idx)

        elif choice == 5:
            overdue_report(active_user)

        elif choice == 6:
            new_active_user = input("Please enter the new username: ").strip()
            try:
                active_user = find_user_or_add_user(data, new_active_user)
                print(f"User Changed. New User is {new_active_user}")
            except ValueError as e:
                print(e)

        elif choice == 7:
            print("See you next time")
            break

        else:
            print("Please enter a valid number")


if __name__ == "__main__":
    main()
