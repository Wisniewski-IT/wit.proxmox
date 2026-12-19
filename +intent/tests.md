# Tests and acceptance criteria: wit.proxmox

Criteria are numbered per `+wit/development/bestpractices/tests.md`. SC references map to `aedar:+wit/specs/aedar/wit-proxmox/spec.md`.

## Commands

| Check | Command |
| --- | --- |
| YAML and Ansible lint | `make lint` |
| Disposable role integration scenarios | `molecule test --all` |

## Acceptance criteria

### A01 Disabled PBS run makes no host changes (spec SC-001)

- A disabled run against the disposable target reports zero host changes.
- No PBS package, service or `/etc/proxmox-backup` configuration is created.

### A02 PBS installation and services converge (spec SC-002)

- An enabled run installs PBS from the declared no-subscription repository.
- `proxmox-backup.service` and `proxmox-backup-proxy.service` are enabled and running.

### A03 Invalid input fails before controlled mutation (spec SC-003)

- Invalid required input, including a mismatched existing datastore backing path, fails validation before the controlled resource is changed.

### A04 Declared datastore is configured (spec SC-004)

- The declared datastore is present and bound to the declared pre-existing path.

### A05 Maintenance configuration is present (spec SC-005)

- Declared prune, garbage-collection and verification settings are present with the declared cadence and retention settings.

### A06 Notification configuration is present (spec SC-006)

- Declared Gotify/SMTP targets and matchers are present with the declared routing rules.

### A07 Unchanged repeat convergence is idempotent (spec SC-007)

- A second unchanged convergence reports zero changes.

### A08 Secret hygiene and protected permissions hold (spec SC-008)

- Review and tests find no plaintext real secret in role defaults, fixtures, templates or output.
- Fixture placeholders are non-functional and managed credential files have restrictive ownership and permissions.

### A09 Unmanaged objects survive and explicit removal works (spec SC-009)

- Pre-existing unmanaged PBS objects remain unchanged.
- Managed objects explicitly marked for removal are removed.

### A10 Documentation states the MVP contract (spec SC-010)

- Documentation accurately states the MVP boundary, prerequisites, supported modes and exclusions, including the prohibition on access-object and PVE integration management.

## Not tested

- Live notification delivery, backup restore, production capacity, off-site replication and live inventory deployment are outside the MVP.
