# Intent: wit.proxmox

## Purpose

`wit.proxmox` is a reusable Ansible role for Proxmox-related infrastructure. The current MVP installs and configures Proxmox Backup Server (PBS) on supported plain Debian hosts in a controlled, idempotent way.

## Scope

- In scope: PBS package installation, datastore configuration, prune/GC retention settings, verification jobs, Gotify/SMTP notification targets and matchers, validation, documentation and disposable Molecule verification.
- Out of scope: PVE integration, PBS users/tokens/ACLs, PBS client backups, restore operations, synchronization/off-site copies, TLS certificate management, disk/mount management and live inventory deployment.

## Operational boundaries

- The role is disabled by default and must not change a host without explicit opt-in.
- Real secrets come only from vault-encrypted inventory variables.
- Tests use disposable fixtures only and never live infrastructure.

## Tests and verification

See [tests and acceptance criteria](tests.md).
