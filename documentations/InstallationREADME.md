# TSMS Installation Guide — Current Desktop Build

This guide installs the application currently present in this repository: a local Python/Tkinter desktop program with JSON-file persistence. It does **not** install the future school-local server, VPN, multi-device offline service, or Telix control plane.

## 1. Requirements

- Python 3.10 or later. Python 3.13 is the current development baseline.
- Tkinter/ttk available in the active Python installation.
- Git (recommended) or a downloaded repository ZIP.
- A user-writable project directory.

The application uses Python's standard library at runtime. Development tools such as Ruff and mypy are optional and configured in `pyproject.toml`.

## 2. Get the source

```bash
git clone https://github.com/SamuelNiiOdoiOddoye/-TSMS-Telix_School_Management_System_New.git
cd -TSMS-Telix_School_Management_System_New
```

Alternatively, download the repository ZIP from GitHub, extract it, and open a terminal in the extracted directory.

## 3. Create a virtual environment

### Windows PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

If activation is blocked, call the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e .
```

### Linux

Install Python, venv support, pip, and Tkinter. On Debian/Ubuntu-based systems:

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip python3-tk
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

Package names vary by distribution.

### macOS

Install a supported Python distribution that includes Tcl/Tk support, then:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

## 4. Verify Tkinter

```bash
python -m tkinter
```

A small test window should appear. Close it. If Tkinter is missing, repair the active Python/Tcl-Tk installation before proceeding; a virtual environment cannot add a missing system component.

## 5. Create the first administrator

From the repository root:

```bash
python -m telix.bootstrap_admin
```

Follow the prompts to create the initial local Super Admin. Use a strong, unique password. The command refuses to replace an existing Super Admin.

Do not put credentials in source files, screenshots, documentation, or shared notes. Demo bootstrap commands are for disposable development data only.

## 6. Launch the application

```bash
python -m telix
```

or:

```bash
python main.py
```

Launch from the repository root. The current application stores its records as local JSON files and is not a coordinated multi-computer deployment.

## 7. Run automated tests

```bash
python -m unittest discover -s tests -t .
```

Optional development tools:

```bash
python -m pip install -e ".[dev]"
python -m ruff check .
python -m ruff format --check .
python -m mypy
```

Use the repository's current CI workflow as the source of truth if commands change.

## 8. Troubleshooting

### `No module named tkinter`

Install the Tkinter/Tcl-Tk component for the active Python distribution. On Linux this is commonly a separate OS package.

### `No module named telix` or imports fail

Confirm the terminal is at the repository root and the intended virtual environment is active. Reinstall the local project with `python -m pip install -e .`.

### Permission or file-write errors

Move the project to a user-writable directory and review operating-system permissions. Do not run as administrator/root simply to bypass a permissions problem.

### No window appears

Confirm that the machine has a graphical desktop session, `python -m tkinter` opens successfully, and inspect the terminal output for a startup exception.

## 9. Data and privacy warning

The current application stores school records in local JSON files. The application storage layer does not encrypt these files at rest. A person with operating-system access to the files may be able to read or alter them. Per-file pre-write backups are not a complete backup and disaster-recovery solution.

Use synthetic records for development and acceptance testing. Do not deploy with sensitive live school data until the school's data protection, access controls, backup process, and operating environment have been reviewed and approved. Never commit data files or share them in ordinary support requests.

## 10. Logging and diagnostic reports

**Implemented:** the application configures local operational logging and installs exception hooks for unhandled Python exceptions, thread exceptions, and Tkinter callback exceptions. When report creation succeeds, a diagnostic text file is saved under the configured application-data `issue_log` directory and the UI displays its saved path.

Reports are not automatically uploaded or emailed. The configured operational log file can also contain exception messages and tracebacks; diagnostic text can include exception details and file paths. Before sharing a report:

1. Open and review it locally.
2. Remove or redact personal information, school details, credentials, secrets, exception text that reveals sensitive values, and unnecessary paths.
3. Share only the sanitized technical information through an approved support channel.

Never attach the school's JSON data files, passwords, private keys, or full data backups. If a report cannot be created, record the operating system, Python version, reproduction steps, expected behaviour, actual behaviour, and sanitized terminal traceback.

The implementation does not claim that every failure mode can always be captured; a process termination, power loss, or failure to write to the diagnostic directory may prevent report creation.

## 11. Further documentation

- [Documentation library](README.md)
- [Current implementation](current_system/readme.md)
- [School user guide](guides/school-user-guide.md)
- [School IT administrator guide](guides/school-it-administrator-guide.md)
- [System Blueprint](system_blueprint/README.md)
- [Manual acceptance checklist](../tests/manual_acceptance.md)