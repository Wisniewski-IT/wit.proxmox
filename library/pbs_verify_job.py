#!/usr/bin/python3
from ansible.module_utils.basic import AnsibleModule
from ansible.module_utils.pbs_cli import (
    cli_args_for_changes,
    desired_changes,
    pbs_json_list,
    run_pbs_cli,
)

DOCUMENTATION = r"""
module: pbs_verify_job
short_description: Manage a Proxmox Backup Server verification job through the local CLI
"""

KEY_MAP = {
    "store": "store",
    "comment": "comment",
    "ignore-verified": "ignore-verified",
    "max-depth": "max-depth",
    "ns": "ns",
    "outdated-after": "outdated-after",
    "read-threads": "read-threads",
    "schedule": "schedule",
    "verify-threads": "verify-threads",
}

ARGUMENTS = {
    "job_id": {"type": "str", "required": True},
    "state": {"type": "str", "choices": ["present", "absent"], "default": "present"},
    "store": {"type": "str"},
    "comment": {"type": "str"},
    "ignore_verified": {"type": "bool"},
    "max_depth": {"type": "int"},
    "ns": {"type": "str"},
    "outdated_after": {"type": "int"},
    "read_threads": {"type": "int"},
    "schedule": {"type": "str"},
    "verify_threads": {"type": "int"},
}


def main():
    module = AnsibleModule(argument_spec=ARGUMENTS, supports_check_mode=True)
    job_id = module.params["job_id"]
    state = module.params["state"]
    objects = pbs_json_list(module, ["verify-job", "list"])
    current = next((item for item in objects if item.get("id") == job_id), None)
    changed = False

    if state == "absent":
        if current is not None:
            if not module.check_mode:
                run_pbs_cli(module, ["verify-job", "remove", job_id])
            changed = True
        module.exit_json(changed=changed, object=current)

    desired = {
        "store": module.params["store"],
        "comment": module.params["comment"],
        "ignore-verified": module.params["ignore_verified"],
        "max-depth": module.params["max_depth"],
        "ns": module.params["ns"],
        "outdated-after": module.params["outdated_after"],
        "read-threads": module.params["read_threads"],
        "schedule": module.params["schedule"],
        "verify-threads": module.params["verify_threads"],
    }
    if current is None:
        if not module.params["store"]:
            module.fail_json(msg="store is required when creating a verification job")
        args = ["verify-job", "create", job_id]
        args.extend(cli_args_for_changes({k: v for k, v in desired.items() if v is not None}, KEY_MAP))
        if not module.check_mode:
            run_pbs_cli(module, args)
        changed = True
    else:
        changes = desired_changes(current, desired)
        if changes:
            args = ["verify-job", "update", job_id]
            args.extend(cli_args_for_changes(changes, KEY_MAP))
            if not module.check_mode:
                run_pbs_cli(module, args)
            changed = True

    result = {"changed": changed}
    if not module.check_mode:
        objects = pbs_json_list(module, ["verify-job", "list"])
        result["object"] = next((item for item in objects if item.get("id") == job_id), None)
    module.exit_json(**result)


if __name__ == "__main__":
    main()
