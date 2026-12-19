#!/usr/bin/python3
from ansible.module_utils.basic import AnsibleModule
from ansible.module_utils.pbs_cli import (
    cli_args_for_changes,
    desired_changes,
    pbs_json_list,
    run_pbs_cli,
)

DOCUMENTATION = r"""
module: pbs_prune_job
short_description: Manage a Proxmox Backup Server prune job through the local CLI
"""

KEY_MAP = {
    "store": "store",
    "schedule": "schedule",
    "comment": "comment",
    "disable": "disable",
    "keep-hourly": "keep-hourly",
    "keep-daily": "keep-daily",
    "keep-last": "keep-last",
    "keep-monthly": "keep-monthly",
    "keep-weekly": "keep-weekly",
    "keep-yearly": "keep-yearly",
    "max-depth": "max-depth",
    "ns": "ns",
}

ARGUMENTS = {
    "job_id": {"type": "str", "required": True},
    "state": {"type": "str", "choices": ["present", "absent"], "default": "present"},
    "store": {"type": "str"},
    "schedule": {"type": "str"},
    "comment": {"type": "str"},
    "disable": {"type": "bool"},
    "keep_hourly": {"type": "int"},
    "keep_daily": {"type": "int"},
    "keep_last": {"type": "int"},
    "keep_monthly": {"type": "int"},
    "keep_weekly": {"type": "int"},
    "keep_yearly": {"type": "int"},
    "max_depth": {"type": "int"},
    "ns": {"type": "str"},
}


def desired_from_params(params):
    return {
        "store": params["store"],
        "schedule": params["schedule"],
        "comment": params["comment"],
        "disable": params["disable"],
        "keep-hourly": params["keep_hourly"],
        "keep-daily": params["keep_daily"],
        "keep-last": params["keep_last"],
        "keep-monthly": params["keep_monthly"],
        "keep-weekly": params["keep_weekly"],
        "keep-yearly": params["keep_yearly"],
        "max-depth": params["max_depth"],
        "ns": params["ns"],
    }


def main():
    module = AnsibleModule(argument_spec=ARGUMENTS, supports_check_mode=True)
    job_id = module.params["job_id"]
    state = module.params["state"]
    objects = pbs_json_list(module, ["prune-job", "list"])
    current = next((item for item in objects if item.get("id") == job_id), None)
    changed = False

    if state == "absent":
        if current is not None:
            if not module.check_mode:
                run_pbs_cli(module, ["prune-job", "remove", job_id])
            changed = True
        module.exit_json(changed=changed, object=current)

    desired = desired_from_params(module.params)
    if current is None:
        for required in ("store", "schedule"):
            if not module.params[required]:
                module.fail_json(msg=f"{required} is required when creating a prune job")
        args = ["prune-job", "create", job_id]
        args.extend(cli_args_for_changes({k: v for k, v in desired.items() if v is not None}, KEY_MAP))
        if not module.check_mode:
            run_pbs_cli(module, args)
        changed = True
    else:
        changes = desired_changes(current, desired)
        if changes:
            args = ["prune-job", "update", job_id]
            args.extend(cli_args_for_changes(changes, KEY_MAP))
            if not module.check_mode:
                run_pbs_cli(module, args)
            changed = True

    result = {"changed": changed}
    if not module.check_mode:
        objects = pbs_json_list(module, ["prune-job", "list"])
        result["object"] = next((item for item in objects if item.get("id") == job_id), None)
    module.exit_json(**result)


if __name__ == "__main__":
    main()
