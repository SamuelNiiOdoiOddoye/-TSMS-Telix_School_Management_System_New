# TSMS Guides

This directory contains practical guidance for people who operate or support TSMS. Follow only instructions that match the installed product version and deployment type.

## Available guides

- [School users](school-user-guide.md) — login, navigation, records, academic workflows, attendance, finance, reports, logout, and safe data handling for the current desktop application.
- [School IT administrators](school-it-administrator-guide.md) — installation, local account bootstrap, data-directory protection, backups, updates, diagnostics, and deployment boundaries.
- [Telix administrators and support personnel](telix-operations-guide.md) — support boundaries, authorized access, issue triage, device lifecycle target procedures, and escalation.

## Version and deployment warning

The current repository application is a local Python/Tkinter desktop application using JSON files. It does not yet implement the target school-local server, school VPN, multi-device offline authorization, device management service, or Telix control plane.

The school IT and Telix operational procedures that refer to those target components are labelled **Target procedure — not yet executable against the current desktop build**. Do not treat a design procedure as an available product feature.

## Safety

- Use synthetic records for testing and demonstrations.
- Never share passwords, school JSON files, private keys, or unreviewed diagnostic reports.
- Do not grant remote access to a school computer merely because a support request has been opened.
- Record and verify authorization before any future privileged support or recovery action.

For the full distinction between current behaviour and target architecture, see [Current System](../current_system/readme.md) and [System Blueprint](../system_blueprint/README.md).