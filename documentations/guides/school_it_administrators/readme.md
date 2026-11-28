# School IT Administrators Documentation

## Purpose

This directory is the entry point for technical and operational guidance for personnel responsible for the TSMS installation and its supporting environment within a school.

## Main guide

Read the [School IT Administrator Guide](../school-it-administrator-guide.md) for guidance on:

- Installing and launching the current desktop application.
- Creating the initial local Super Admin account.
- Managing current application accounts and roles.
- Protecting local JSON data and backups.
- Handling logs and diagnostic reports.
- Applying updates and following change-control practices.
- Understanding the boundary between the current desktop application and the planned school-local deployment.

## Current implementation boundary

The current application runs locally on one computer and stores records in JSON files. It does not currently implement the planned school-local server, school VPN, multi-device authorization, offline authorization periods, device registration/revocation, or synchronization services.

Procedures for those future components are design guidance only. They must not be treated as executable instructions for the current desktop build.

## Responsibilities

School IT administrators should protect the installation and its data directory, restrict operating-system access, maintain independently protected backups, test restoration in a disposable environment, and ensure that synthetic test data is not confused with production school records.
