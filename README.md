# Task Manager with Deadline (CLI)

A simple **Command Line Task Manager**. It supports user-based task creation, listing, completion, removal, and **overdue reports**. Data is stored in `data.json`. Includes **unit** and **CLI integration** tests using Pytest.

## Table of Contents
- [Features](#features)
- [Project Structure](#project-structure)
- [Requirements](#requirements)
- [Installation](#installation)
- [Usage](#usage)
- [Testing](#testing)
- [Common Issues](#common-issues)
- [License](#license)

## Features
- Add or detect users automatically
- Add tasks with title and deadline (`YYYY-MM-DD`)
- List tasks with status indicators:
  - `✔ Completed`
  - `⚠ Overdue`
  - `⏳ Soon (≤3 days)`
  - `Open`
  - `❓ Invalid deadline`
- Mark tasks as completed
- Remove tasks
- Generate overdue task reports
- Persistent storage in `data.json`

## Project Structure
```
Task-Manager-With-Deadline/
├─ main.py                  # Application code (CLI + functions)
├─ data.json                # Data file (auto-generated)
└─ tests/
   └─ test_task_manager.py  # Pytest tests (unit + CLI)
```

> Note: In tests, `DATA_PATH` is monkeypatched to a temporary JSON file so your actual data file is safe.

## Requirements
- Python 3.10+
- Pip package manager

Other than Python's standard libraries, only `pytest` is required for testing.

## Installation
```bash
# (Optional) Create virtual environment
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
# source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Usage
```bash
# Run from project root
python main.py
```

The main menu:
```
1.Add Task  2.List Tasks  3.Complete Task  4.Remove Task  5.Overdue Report  6.Switch User  7.Exit
```

## Testing
Run all tests:
```bash
pytest -v
```

Run specific tests, e.g., `load_from_file`:
```bash
pytest -k load_from_file -v
```

> ⚠️ If you are on Windows with folder names in another language or containing spaces, run pytest from the **project root** to avoid `ModuleNotFoundError: No module named 'main'`.

## Common Issues

**`ModuleNotFoundError: No module named 'main'`**
- Run pytest from the project root:
  ```bash
  pytest -q
  ```
- Or add the project root path at the top of the test file:
  ```python
  import sys
  from pathlib import Path
  sys.path.append(str(Path(__file__).resolve().parents[1]))
  import main as app
  ```

**Removed task still appears in output**
- The CLI output includes the task list **before deletion**. Workaround: Perform the deletion in one run, and then list tasks again in a separate run.

## License
This project is for educational and personal use. You may add an `MIT` license file if desired.
