# Deployment profiles

Copy `school-local.example.json` for each school installation, replace the
tenant UUID and slug, and choose school-owned data and backup directories.
Validate and load profiles through `DeploymentProfile.load`; do not commit
production credentials, certificates, encryption keys, or personal data.
