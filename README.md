# wit.proxmox

`wit.proxmox` installs and configures Proxmox Backup Server (PBS) on a plain Debian host with Ansible. The role is disabled by default and changes a host only after explicit inventory opt-in.

The current MVP is deliberately narrow: PBS server installation and server-side configuration only.

## Supported platform

- Debian 13 (trixie)
- x86_64
- systemd
- Ansible core 2.15 or newer
- Proxmox Backup Server 4.x from the configured trixie repository; the Molecule baseline was verified with 4.2.15-1

The role must run as root or with privilege escalation on the target.

The target needs outbound access to the Debian and Proxmox package repositories, or equivalent mirrors. Molecule tests use disposable Docker containers only.

## MVP scope

In scope:

- verified Proxmox archive-keyring bootstrap
- deb822 `pbs-no-subscription` repository configuration
- installation of the minimal `proxmox-backup-server` package
- enablement and startup of `proxmox-backup.service` and `proxmox-backup-proxy.service`
- datastore reconciliation
- role-generated prune jobs and datastore garbage-collection schedules
- verification jobs
- Gotify and SMTP notification endpoints
- notification matchers
- explicit removal of declared managed objects
- preservation of undeclared, unmanaged PBS objects

Out of scope:

- TLS certificate management
- PBS users, API tokens, ACLs or other access objects
- PVE storage registration or PVE backup jobs
- PBS client or file-level backups
- remote/sync jobs and off-site copies
- restore tests or restore operations
- disk partitioning, filesystem creation, mount management or capacity planning
- PBS package removal or operating-system reinstallation
- live notification delivery tests

## Repository decision and risk

The owner selected the Proxmox `pbs-no-subscription` repository for the MVP. Proxmox positions the enterprise repository as the production recommendation. This role documents and implements the owner decision; it does not silently switch repositories.

The initial Proxmox archive keyring is downloaded only when missing and must match the documented SHA-256:

`136673be77aba35dcce385b28737689ad64fd785a797e57897589aed08db6e45`

After Proxmox's keyring package is installed, package-owned keyring updates are accepted. The role does not fight the package for ownership.

## Security and secrets

- Real Gotify tokens and SMTP passwords must come only from vault-encrypted inventory variables.
- Secrets must never be placed in role defaults or committed inventory examples.
- Notification tasks use `no_log`.
- PBS private notification configuration is written with `root:root` ownership and mode `0600`.
- Molecule fixture values are non-functional placeholders, not credentials.

## Datastore prerequisite

Datastore backing paths are prepared outside this role. Before convergence, each declared path must:

- already exist
- be a directory
- be accessible and writable for the PBS `backup` user after package installation

The path does not have to be a mountpoint and does not have to be owned by `backup:backup`, but access must be correct. The role rejects missing, non-directory or unsuitable paths instead of recursively changing ownership or permissions.

An existing datastore with the same name but a different backing path fails the run. The role never moves a datastore automatically.

## Activation

```yaml
wit_proxmox_pbs_enabled: true
```

The default is `false`. With the default, validation structure is loaded but installation and reconciliation are skipped and the role must not mutate the host.

## Input contract

### Repository

```yaml
wit_proxmox_pbs_repository:
  uri: "http://download.proxmox.com/debian/pbs"
  suite: "trixie"
  component: "pbs-no-subscription"
  key_url: "https://enterprise.proxmox.com/debian/proxmox-archive-keyring-trixie.gpg"
  key_sha256: "136673be77aba35dcce385b28737689ad64fd785a797e57897589aed08db6e45"
```

### Datastores

```yaml
wit_proxmox_pbs_datastores:
  - name: example
    path: /mnt/pbs/example
    state: present
    comment: example store
    gc_schedule: weekly
    prune_schedule: daily
    keep_last: 7
    keep_daily: 14
    keep_weekly: 4
    keep_monthly: 6
    verify_new: true
    notification_mode: notification-system
```

`prune_schedule` requires at least one positive retention value. Retention values without `prune_schedule` are invalid. For each datastore with prune settings, the role manages a generated prune job named `wit-proxmox-<datastore-name>`.

`state: absent` removes the PBS datastore configuration only. It does not pass `--destroy-data`, delete backup data or delete the backing directory. To remove a managed object, first mark it `absent`; simply deleting its inventory declaration is not a removal request because undeclared objects are treated as unmanaged.

### Verification jobs

```yaml
wit_proxmox_pbs_verify_jobs:
  - id: verify-example
    store: example
    state: present
    schedule: weekly
    ignore_verified: true
    outdated_after: 30
    max_depth: 7
```

The job `id` is the stable object identity. `state: absent` removes only that job.

### Notification targets and matchers

```yaml
wit_proxmox_pbs_notification_targets:
  - name: gotify-example
    type: gotify
    state: present
    server: https://gotify.example.invalid
    token: "{{ vault_example_gotify_token }}"
  - name: smtp-example
    type: smtp
    state: present
    server: smtp.example.invalid
    from_address: pbs@example.invalid
    mailto:
      - admin@example.invalid
    mode: starttls
    port: 587
    username: pbs@example.invalid
    password: "{{ vault_example_smtp_password }}"

wit_proxmox_pbs_notification_matchers:
  - name: backup-failures
    state: present
    targets:
      - gotify-example
      - smtp-example
    mode: any
    match_severity:
      - error
      - warning
```

Supported endpoint keys include server, author, comment, disable, mail recipients, mode, port and username where PBS supports them for the endpoint type. Matchers support targets, mode, severity/calendar/field matches, expression, inversion, comment and disable. Native PBS validation remains the final authority for schedule and matcher syntax.

## Reconciliation behavior

- Existing PBS installations are preserved; the role does not reinstall or reset them.
- Objects are compared before create or update so unchanged convergence is idempotent.
- Undeclared PBS objects are not deleted or modified.
- Only objects explicitly declared with `state: absent` are removed.
- Verification jobs marked absent are removed before datastores so dependent jobs do not block datastore removal.
- Dependent matchers marked absent are removed before endpoints.
- Removing a notification endpoint also removes its protected credential section.
- The managed private notification file is corrected to `root:root` ownership and mode `0600` when it drifts.
- No service is restarted blindly on an unchanged run.

## Testing

```bash
make deps
make lint
molecule test --all
```

The `default` scenario covers positive convergence, idempotence, negative validation, unmanaged-object preservation, explicit removal and protected-file permissions. The `disabled` scenario covers the no-opt-in control.

The tests do not prove live notification delivery, backup correctness, restore correctness, performance, production capacity or off-site replication.

## License

MIT

## Author

Manfred Wisniewski - WIT Solutions
