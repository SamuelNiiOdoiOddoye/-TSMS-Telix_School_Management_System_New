# Test Files and Demonstration Data

## Purpose

This directory contains synthetic sample datasets used during development, testing, and demonstrations of the Telix School Management System.

The files are fictional demonstration data. They are not real school records and do not represent actual students, parents, teachers, or staff.

## Included datasets

| File | Purpose |
|---|---|
| `academic_report.csv` | Sample academic report data for testing report handling and related workflows. |
| `student_parent_report.csv` | Sample student and parent/guardian report data for testing report handling. |
| `teacher_report.csv` | Sample teacher report data for testing report handling. |

## Usage

- Use these datasets as predictable sample inputs during development, testing, and demonstrations.
- Keep the files in this directory unless a deliberate test-data reorganisation is approved.
- Do not treat the sample rows as production school information.
- Do not import these files into a school's live production records.
- Do not use this directory to store real student, parent/guardian, teacher, or staff information.
- Any new datasets added here must contain fictional values and must be documented in this README.

## Data handling

Although the current files are synthetic, treat the directory as test fixtures rather than as an operational data store. Do not add passwords, API keys, private credentials, or real personal information.

When changing a dataset, check that its columns and sample values remain suitable for the tests or demonstrations that consume it. Update the table above whenever a dataset is added, renamed, or removed.
