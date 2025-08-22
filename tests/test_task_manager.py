
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))
import json
from datetime import date
import builtins
import pytest

import sys
sys.path.insert(0, './src')
import main as app

# ──────────────────────────────────────────────────────────────────────────────
# Fixtures & Helpers
# ──────────────────────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def use_temp_data_file(tmp_path, monkeypatch):
    """
    Redirect DATA_PATH to an isolated temp data.json for every test.
    """
    data_path = tmp_path / "data.json"
    monkeypatch.setattr(app, "DATA_PATH", data_path, raising=True)
    yield


@pytest.fixture
def freeze_today(monkeypatch):
    """
    Freeze the _today() function for deterministic date-based status tests.
    Only works if your main script defines _today().
    """
    if hasattr(app, "_today"):
        monkeypatch.setattr(app, "_today", lambda: date(2025, 8, 21), raising=True)
    yield


def read_json(path):
    """
    Utility function: read and parse JSON from a given file path.
    """
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def run_main_with_inputs(inputs, monkeypatch, capsys):
    """
    Helper for integration tests:
    Feeds a sequence of inputs into input(), runs app.main(),
    and returns the captured stdout output.
    """
    it = iter(inputs)
    monkeypatch.setattr(builtins, "input", lambda *args, **kwargs: next(it))
    app.main()
    captured = capsys.readouterr()
    return captured.out


# ──────────────────────────────────────────────────────────────────────────────
# Unit Tests
# ──────────────────────────────────────────────────────────────────────────────

# is_valid_date
def test_is_valid_date_ok():
    assert app.is_valid_date("2025-12-31") is True

@pytest.mark.parametrize("s", ["31-12-2025", "2025/12/31", "2025-13-01", "abcd", "", None])
def test_is_valid_date_invalid(s):
    assert app.is_valid_date(s) is False

def test_is_valid_date_leap_years():
    assert app.is_valid_date("2024-02-29") is True   # Leap year
    assert app.is_valid_date("2025-02-29") is False  # Non-leap year


# load_from_file
def test_load_from_file_when_file_not_exists(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "DATA_PATH", tmp_path / "data.json", raising=True)
    assert app.load_from_file() == {"users": []}

def test_load_from_file_when_file_empty(tmp_path, monkeypatch):
    p = tmp_path / "data.json"
    p.write_text("", encoding="utf-8")
    monkeypatch.setattr(app, "DATA_PATH", p, raising=True)
    assert app.load_from_file() == {"users": []}

def test_load_from_file_when_json_invalid(tmp_path, monkeypatch):
    p = tmp_path / "data.json"
    p.write_text("{ invalid json", encoding="utf-8")
    monkeypatch.setattr(app, "DATA_PATH", p, raising=True)
    assert app.load_from_file() == {"users": []}

@pytest.mark.parametrize("invalid_content", [
    "[]",
    '{"u": []}',
    '{"users": "string"}',
])
def test_load_from_file_when_structure_invalid(tmp_path, monkeypatch, invalid_content):
    p = tmp_path / "data.json"
    p.write_text(invalid_content, encoding="utf-8")
    monkeypatch.setattr(app, "DATA_PATH", p, raising=True)
    assert app.load_from_file() == {"users": []}

def test_load_from_file_when_valid_json(tmp_path, monkeypatch):
    p = tmp_path / "data.json"
    valid = {"users": [{"name": "Ali", "tasks": []}]}
    p.write_text(json.dumps(valid), encoding="utf-8")
    monkeypatch.setattr(app, "DATA_PATH", p, raising=True)
    assert app.load_from_file() == valid


# save_to_file
def test_save_to_file(tmp_path, monkeypatch):
    p = tmp_path / "data.json"
    monkeypatch.setattr(app, "DATA_PATH", p, raising=True)
    data = {"users": [{"name": "Ali", "tasks": []}]}
    app.save_to_file(data)
    saved = json.loads(p.read_text(encoding="utf-8"))
    assert saved == data


# find_user_or_add_user
def test_find_user_or_add_user_returns_existing_and_no_duplicate():
    data = {"users": [{"name": "Ali", "tasks": []}]}
    u1 = app.find_user_or_add_user(data, "Ali")
    assert u1 is data["users"][0]
    assert len(data["users"]) == 1

def test_find_user_or_add_user_adds_new_and_persists(tmp_path, monkeypatch):
    p = tmp_path / "data.json"
    monkeypatch.setattr(app, "DATA_PATH", p, raising=True)
    data = {"users": []}
    u = app.find_user_or_add_user(data, "  Veli  ")
    assert u["name"] == "Veli" and u["tasks"] == []
    saved = json.loads(p.read_text(encoding="utf-8"))
    assert saved["users"][0]["name"] == "Veli"

def test_find_user_or_add_user_empty_name_raises():
    data = {"users": []}
    with pytest.raises(ValueError):
        app.find_user_or_add_user(data, "   ")


# add_task
def test_add_task_success_persists(tmp_path, monkeypatch):
    p = tmp_path / "data.json"
    monkeypatch.setattr(app, "DATA_PATH", p, raising=True)
    data = {"users": [{"name": "Ali", "tasks": []}]}
    user = data["users"][0]
    ok = app.add_task(data, user, "T1", "2025-08-25")
    assert ok is True
    saved = json.loads(p.read_text(encoding="utf-8"))
    assert saved["users"][0]["tasks"][0] == {"title": "T1", "deadline": "2025-08-25", "done": False}

def test_add_task_invalid_date_no_persist(tmp_path, monkeypatch, capsys):
    p = tmp_path / "data.json"
    monkeypatch.setattr(app, "DATA_PATH", p, raising=True)
    data = {"users": [{"name": "Ali", "tasks": []}]}
    user = data["users"][0]
    ok = app.add_task(data, user, "T1", "25-08-2025")
    out = capsys.readouterr().out
    assert ok is False
    assert "Invalid date format" in out
    assert not p.exists()

def test_add_task_empty_title_defaults(tmp_path, monkeypatch):
    p = tmp_path / "data.json"
    monkeypatch.setattr(app, "DATA_PATH", p, raising=True)
    data = {"users": [{"name": "Ali", "tasks": []}]}
    user = data["users"][0]
    app.add_task(data, user, "", "2025-08-25")
    saved = json.loads(p.read_text(encoding="utf-8"))
    assert saved["users"][0]["tasks"][0]["title"] == "(no title)"


# list_tasks
def test_list_tasks_statuses(freeze_today, capsys):
    user = {"name": "Ali", "tasks": [
        {"title": "Done", "deadline": "2025-08-20", "done": True},
        {"title": "Overdue", "deadline": "2025-08-20", "done": False},
        {"title": "Soon", "deadline": "2025-08-23", "done": False},
        {"title": "Open", "deadline": "2025-08-30", "done": False},
        {"title": "Invalid", "deadline": "2025/08/21", "done": False},
    ]}
    app.list_tasks(user)
    out = capsys.readouterr().out
    assert "✔ Completed" in out
    assert "⚠ Overdue" in out
    assert "⏳ Soon (≤3 days)" in out
    assert "Open" in out
    assert "❓ Invalid deadline" in out

def test_list_tasks_empty_shows_message(capsys):
    app.list_tasks({"name": "Ali", "tasks": []})
    assert "No task" in capsys.readouterr().out


# complete_a_task
def test_complete_a_task_valid_index_persists(tmp_path, monkeypatch, capsys):
    p = tmp_path / "data.json"
    monkeypatch.setattr(app, "DATA_PATH", p, raising=True)
    data = {"users": [{"name": "Ali", "tasks": [{"title": "T1", "deadline": "2025-08-25", "done": False}]}]}
    user = data["users"][0]
    app.complete_a_task(data, user, 1)
    out = capsys.readouterr().out
    assert "marked as completed" in out
    saved = json.loads(p.read_text(encoding="utf-8"))
    assert saved["users"][0]["tasks"][0]["done"] is True

@pytest.mark.parametrize("idx", [0, -1, 2])
def test_complete_a_task_invalid_index_message(idx, capsys):
    data = {"users": [{"name": "Ali", "tasks": [{"title": "T1", "deadline": "2025-08-25", "done": False}]}]}
    user = data["users"][0]
    app.complete_a_task(data, user, idx)
    out = capsys.readouterr().out
    assert "Please select a valid task index" in out
    assert user["tasks"][0]["done"] is False


# remove_a_task
def test_remove_a_task_valid_index_persists(tmp_path, monkeypatch, capsys):
    p = tmp_path / "data.json"
    monkeypatch.setattr(app, "DATA_PATH", p, raising=True)
    data = {"users": [{"name": "Ali", "tasks": [
        {"title": "T1", "deadline": "2025-08-25", "done": False},
        {"title": "T2", "deadline": "2025-08-26", "done": False},
    ]}]}
    user = data["users"][0]
    app.save_to_file(data)
    app.remove_a_task(data, user, 1)
    out = capsys.readouterr().out
    assert "Removed:" in out
    saved = json.loads(p.read_text(encoding="utf-8"))
    assert len(saved["users"][0]["tasks"]) == 1
    assert saved["users"][0]["tasks"][0]["title"] == "T2"

@pytest.mark.parametrize("idx", [0, -1, 3])
def test_remove_a_task_invalid_index_message(idx, capsys):
    data = {"users": [{"name": "Ali", "tasks": [{"title": "T1", "deadline": "2025-08-25", "done": False}]}]}
    user = data["users"][0]
    app.remove_a_task(data, user, idx)
    out = capsys.readouterr().out
    assert "Please select a valid task index" in out
    assert len(user["tasks"]) == 1


# overdue_report
def test_overdue_report_none(freeze_today, capsys):
    user = {"name": "Ali", "tasks": [
        {"title": "Open", "deadline": "2025-08-30", "done": False},
        {"title": "Done", "deadline": "2025-08-20", "done": True},
    ]}
    app.overdue_report(user)
    assert "No overdue tasks." in capsys.readouterr().out

def test_overdue_report_lists_items(freeze_today, capsys):
    user = {"name": "Ali", "tasks": [
        {"title": "Late1", "deadline": "2025-08-20", "done": False},
        {"title": "Late2", "deadline": "2025-08-19", "done": False},
    ]}
    app.overdue_report(user)
    out = capsys.readouterr().out
    assert "Overdue Tasks:" in out
    assert "- Late1 (Deadline: 2025-08-20)" in out
    assert "- Late2 (Deadline: 2025-08-19)" in out

def test_overdue_report_invalid_deadlines(freeze_today, capsys):
    user = {"name": "Ali", "tasks": [
        {"title": "Bad", "deadline": "2025/08/21", "done": False},
    ]}
    app.overdue_report(user)
    out = capsys.readouterr().out
    assert "Tasks with invalid deadline:" in out
    assert "- Bad (Deadline: 2025/08/21)" in out


# ──────────────────────────────────────────────────────────────────────────────
# CLI Integration Tests (app.main)
# ──────────────────────────────────────────────────────────────────────────────

def test_cli_add_list_exit(tmp_path, monkeypatch, capsys):
    inputs = ["Ali", "1", "T1", "2025-08-25", "2", "7"]
    out = run_main_with_inputs(inputs, monkeypatch, capsys)
    assert "Task added." in out
    assert "T1 (2025-08-25)" in out

def test_cli_add_invalid_then_valid_date(monkeypatch, capsys):
    inputs = ["Ali", "1", "T2", "25-08-2025", "2025-08-25", "7"]
    out = run_main_with_inputs(inputs, monkeypatch, capsys)
    assert "Invalid date format" in out
    assert "Task added." in out

def test_cli_complete_flow(monkeypatch, capsys):
    inputs = ["Ali", "1", "T1", "2025-08-25", "3", "1", "2", "7"]
    out = run_main_with_inputs(inputs, monkeypatch, capsys)
    assert "marked as completed" in out
    assert "✔ Completed" in out

def test_cli_remove_flow(tmp_path, monkeypatch, capsys):
    data_path = tmp_path / "data.json"
    monkeypatch.setattr(app, "DATA_PATH", data_path, raising=True)
    out1 = run_main_with_inputs(
        ["Ali", "1", "T1", "2025-08-25", "4", "1", "7"],
        monkeypatch, capsys
    )
    assert "Removed:" in out1
    out2 = run_main_with_inputs(
        ["Ali", "2", "7"],
        monkeypatch, capsys
    )
    assert "T1 (2025-08-25)" not in out2

def test_cli_switch_user_isolation(monkeypatch, capsys):
    inputs = ["Ali", "1", "A-task", "2025-08-25", "6", "Veli", "2", "6", "Ali", "2", "7"]
    out = run_main_with_inputs(inputs, monkeypatch, capsys)
    assert "No task" in out
    assert "A-task (2025-08-25)" in out

def test_cli_invalid_menu_and_index(monkeypatch, capsys):
    inputs = ["Ali", "9", "3", "1", "7"]
    out = run_main_with_inputs(inputs, monkeypatch, capsys)
    assert "Please enter a valid number" in out or "Invalid input" in out
    assert "No task" in out or "Please select a valid task index" in out

def test_cli_persistence_across_runs(tmp_path, monkeypatch, capsys):
    data_path = tmp_path / "data.json"
    monkeypatch.setattr(app, "DATA_PATH", data_path, raising=True)

    # First run: Add task
    inputs1 = ["Ali", "1", "T1", "2025-08-25", "7"]
    run_main_with_inputs(inputs1, monkeypatch, capsys)

    # Second run: List tasks
    inputs2 = ["Ali", "2", "7"]
    out2 = run_main_with_inputs(inputs2, monkeypatch, capsys)
    assert "T1 (2025-08-25)" in out2
