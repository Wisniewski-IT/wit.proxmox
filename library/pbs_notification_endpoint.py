#!/usr/bin/python3
import os
import re
import stat
import tempfile

from ansible.module_utils.basic import AnsibleModule
from ansible.module_utils.pbs_cli import (
    cli_args_for_changes,
    desired_changes,
    pbs_json_list,
    run_pbs_cli,
)

DOCUMENTATION = r"""
module: pbs_notification_endpoint
short_description: Manage a PBS Gotify or SMTP notification endpoint through the local CLI
"""

PRIVATE_PATH = "/etc/proxmox-backup/notifications-priv.cfg"
SECRET_PLACEHOLDER = "wit-proxmox-placeholder-not-a-secret"

PUBLIC_FIELDS = {
    "gotify": {
        "server": "server",
        "comment": "comment",
        "disable": "disable",
    },
    "smtp": {
        "server": "server",
        "from-address": "from-address",
        "author": "author",
        "comment": "comment",
        "disable": "disable",
        "mailto": "mailto",
        "mailto-user": "mailto-user",
        "mode": "mode",
        "port": "port",
        "username": "username",
    },
}

ARGUMENTS = {
    "name": {"type": "str", "required": True},
    "endpoint_type": {"type": "str", "choices": ["gotify", "smtp"], "required": True},
    "state": {"type": "str", "choices": ["present", "absent"], "default": "present"},
    "server": {"type": "str"},
    "from_address": {"type": "str"},
    "author": {"type": "str"},
    "comment": {"type": "str"},
    "disable": {"type": "bool"},
    "mailto": {"type": "list", "elements": "str"},
    "mailto_user": {"type": "list", "elements": "str"},
    "mode": {"type": "str", "choices": ["insecure", "starttls", "tls"]},
    "port": {"type": "int"},
    "username": {"type": "str"},
    "token": {"type": "str", "no_log": True},
    "password": {"type": "str", "no_log": True},
}


def endpoint_objects(module, endpoint_type):
    return pbs_json_list(module, ["notification", "endpoint", endpoint_type, "list"])


def section_bounds(lines, header):
    start = None
    for index, line in enumerate(lines):
        if line == header:
            start = index
            break
    if start is None:
        return None, None
    end = len(lines)
    for index in range(start + 1, len(lines)):
        if re.match(r"^\S+:\s+\S+", lines[index]):
            end = index
            break
    return start, end


def write_private_lines(module, lines):
    directory = os.path.dirname(PRIVATE_PATH)
    fd, tmp_path = tempfile.mkstemp(prefix=".notifications-priv.", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines).rstrip("\n") + "\n")
        os.chown(tmp_path, 0, 0)
        os.chmod(tmp_path, 0o600)
        os.replace(tmp_path, PRIVATE_PATH)
    except Exception as exc:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        module.fail_json(msg="unable to write PBS private notification configuration", error=str(exc))


def update_private_secret(module, endpoint_type, name, secret_key, secret):
    if secret is None:
        return False
    try:
        with open(PRIVATE_PATH, encoding="utf-8") as handle:
            text = handle.read()
    except FileNotFoundError:
        text = ""
    lines = text.splitlines()
    header = f"{endpoint_type}: {name}"
    start, end = section_bounds(lines, header)
    changed = False

    if start is None:
        if lines and lines[-1] != "":
            lines.append("")
        lines.extend([header, f"\t{secret_key} {secret}"])
        changed = True
    else:
        property_index = None
        current_value = None
        for index in range(start + 1, end):
            match = re.match(rf"^\s*{re.escape(secret_key)}\s+(.*)$", lines[index])
            if match:
                property_index = index
                current_value = match.group(1)
                break
        if current_value == secret:
            return False
        if property_index is None:
            lines.insert(start + 1, f"\t{secret_key} {secret}")
        else:
            lines[property_index] = f"\t{secret_key} {secret}"
        changed = True

    if changed:
        write_private_lines(module, lines)
    return changed


def ensure_private_file_permissions(module):
    try:
        current = os.stat(PRIVATE_PATH)
    except FileNotFoundError:
        return False
    changed = False
    if current.st_uid != 0 or current.st_gid != 0:
        if not module.check_mode:
            os.chown(PRIVATE_PATH, 0, 0)
        changed = True
    if stat.S_IMODE(current.st_mode) != 0o600:
        if not module.check_mode:
            os.chmod(PRIVATE_PATH, 0o600)
        changed = True
    return changed


def remove_private_section(module, endpoint_type, name):
    try:
        with open(PRIVATE_PATH, encoding="utf-8") as handle:
            text = handle.read()
    except FileNotFoundError:
        return False
    lines = text.splitlines()
    header = f"{endpoint_type}: {name}"
    start, end = section_bounds(lines, header)
    if start is None:
        return False
    del lines[start:end]
    if not module.check_mode:
        write_private_lines(module, lines)
    return True


def params_to_desired(module):
    params = module.params
    desired = {}
    for json_key, cli_key in PUBLIC_FIELDS[params["endpoint_type"]].items():
        ansible_key = cli_key.replace("-", "_")
        desired[json_key] = params.get(ansible_key)
    return desired


def main():
    module = AnsibleModule(argument_spec=ARGUMENTS, supports_check_mode=True)
    params = module.params
    name = params["name"]
    endpoint_type = params["endpoint_type"]
    objects = endpoint_objects(module, endpoint_type)
    current = next((item for item in objects if item.get("name") == name), None)
    changed = False

    if params["state"] == "absent":
        if current is not None:
            if not module.check_mode:
                run_pbs_cli(module, ["notification", "endpoint", endpoint_type, "delete", name])
            changed = True
        if remove_private_section(module, endpoint_type, name):
            changed = True
        module.exit_json(changed=changed, object=current)

    desired = params_to_desired(module)
    if endpoint_type == "gotify" and not params["token"]:
        module.fail_json(msg="token is required for a Gotify endpoint")
    if endpoint_type == "smtp" and not params["from_address"]:
        module.fail_json(msg="from_address is required for an SMTP endpoint")
    if not params["server"]:
        module.fail_json(msg="server is required for a notification endpoint")

    if current is None:
        args = ["notification", "endpoint", endpoint_type, "create", name]
        public_values = {k: v for k, v in desired.items() if v is not None}
        args.extend(cli_args_for_changes(public_values, PUBLIC_FIELDS[endpoint_type]))
        if endpoint_type == "gotify":
            args.extend(["--token", SECRET_PLACEHOLDER])
        if not module.check_mode:
            run_pbs_cli(module, args)
        changed = True
    else:
        changes = desired_changes(current, desired)
        if changes:
            args = ["notification", "endpoint", endpoint_type, "update", name]
            args.extend(cli_args_for_changes(changes, PUBLIC_FIELDS[endpoint_type]))
            if not module.check_mode:
                run_pbs_cli(module, args)
            changed = True

    if not module.check_mode:
        secret_key = "token" if endpoint_type == "gotify" else "password"
        secret = params["token"] if endpoint_type == "gotify" else params["password"]
        if update_private_secret(module, endpoint_type, name, secret_key, secret):
            changed = True
        if ensure_private_file_permissions(module):
            changed = True
        objects = endpoint_objects(module, endpoint_type)
        current = next((item for item in objects if item.get("name") == name), None)
    module.exit_json(changed=changed, object=current)


if __name__ == "__main__":
    main()
