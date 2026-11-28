# Telix Team Documentation

## Purpose

This directory is the entry point for internal operational guidance for authorised Telix personnel involved in development support, technical support, platform administration, and future deployment operations.

## Main guide

Read the [Telix Administration and Support Guide](../telix-operations-guide.md) for guidance on:

- Supporting the current local desktop application.
- Collecting and sanitising diagnostic information.
- Respecting school and Telix access boundaries.
- Handling support requests and suspected incidents.
- Understanding target device registration, authorization, revocation, and replacement workflows.
- Supporting backup and recovery without assuming unrestricted access to school data.

## Current implementation boundary

The checked-in application is a local Python/Tkinter desktop application using JSON-file persistence. It does not currently provide a Telix control plane, remote device management, school VPN, centralized device authorization, or remote-control capability.

Any procedures describing those future services are target operating procedures, not available product functionality.

## Security principles

- A support request is not authorization to access a school's records or devices.
- Request only the minimum technical information needed to diagnose an issue.
- Do not routinely request passwords, school JSON files, or full data backups.
- Privileged support and recovery actions must require appropriate authorization and be attributable and documented.
- Do not claim that a device has been revoked, wiped, or recovered unless the system confirms the action.
