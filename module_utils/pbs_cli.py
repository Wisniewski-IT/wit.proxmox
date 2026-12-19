import json


def cli_bool(value):
    return "true" if value else "false"


def run_pbs_cli(module, args, check_rc=True):
    cmd = ["proxmox-backup-manager"] + args
    rc, stdout, stderr = module.run_command(cmd, check_rc=False)
    if check_rc and rc != 0:
        module.fail_json(msg="proxmox-backup-manager failed", rc=rc, stdout=stdout, stderr=stderr, cmd=cmd)
    return rc, stdout, stderr


def pbs_json_list(module, list_args):
    rc, stdout, stderr = run_pbs_cli(module, list_args + ["--output-format", "json"])
    try:
        data = json.loads(stdout or "[]")
    except (TypeError, ValueError) as exc:
        module.fail_json(msg="unable to parse PBS JSON output", error=str(exc), stdout=stdout, stderr=stderr)
    if not isinstance(data, list):
        module.fail_json(msg="unexpected PBS JSON list output", stdout=stdout)
    return data


def cli_option_args(cli_key, value):
    if isinstance(value, bool):
        return [f"--{cli_key}", cli_bool(value)]
    if isinstance(value, (list, tuple)):
        args = []
        for item in value:
            args.extend([f"--{cli_key}", str(item)])
        return args
    return [f"--{cli_key}", str(value)]


def desired_changes(current, desired):
    changes = {}
    for json_key, value in desired.items():
        if value is None:
            continue
        if current.get(json_key) != value:
            changes[json_key] = value
    return changes


def cli_args_for_changes(changes, key_map):
    args = []
    for json_key, value in changes.items():
        args.extend(cli_option_args(key_map.get(json_key, json_key), value))
    return args
