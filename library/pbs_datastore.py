#!/usr/bin/python3
from ansible.module_utils.basic import AnsibleModule
from ansible.module_utils.pbs_cli import (
    cli_args_for_changes,
    desired_changes,
    pbs_json_list,
    run_pbs_cli,
)

DOCUMENTATION = r"""
module: pbs_datastore
short_description: Manage a Proxmox Backup Server datastore through the local CLI
options:
  name:
    type: str
    required: true
  path:
    type: str
  state:
    type: str
    choices: [present, absent]
    default: present
  comment:
    type: str
  gc_schedule:
    type: str
  verify_new:
    type: bool
  notification_mode:
    type: str
"""

KEY_MAP = {
    "comment": "comment",
    "gc-schedule": "gc-schedule",
    "verify-new": "verify-new",
    "notification-mode": "notification-mode",
}


def main():
    module = AnsibleModule(
        argument_spec={
            "name": {"type": "str", "required": True},
            "path": {"type": "str"},
            "state": {"type": "str", "choices": ["present", "absent"], "default": "present"},
            "comment": {"type": "str"},
            "gc_schedule": {"type": "str"},
            "verify_new": {"type": "bool"},
            "notification_mode": {"type": "str"},
        },
        supports_check_mode=True,
    )
    name = module.params["name"]
    state = module.params["state"]
    objects = pbs_json_list(module, ["datastore", "list"])
    current = next((item for item in objects if item.get("name") == name), None)
    changed = False

    if state == "absent":
        if current is not None:
            if not module.check_mode:
                run_pbs_cli(module, ["datastore", "remove", name])
            changed = True
        module.exit_json(changed=changed, object=current)

    desired = {
        "comment": module.params["comment"],
        "gc-schedule": module.params["gc_schedule"],
        "verify-new": module.params["verify_new"],
        "notification-mode": module.params["notification_mode"],
    }
    if current is None:
        if not module.params["path"]:
            module.fail_json(msg="path is required when creating a datastore")
        args = ["datastore", "create", name, module.params["path"]]
        args.extend(cli_args_for_changes({k: v for k, v in desired.items() if v is not None}, KEY_MAP))
        if not module.check_mode:
            run_pbs_cli(module, args)
        changed = True
    else:
        if module.params["path"] and current.get("path") != module.params["path"]:
            module.fail_json(
                msg="existing datastore backing path differs from declared path",
                current_path=current.get("path"),
                declared_path=module.params["path"],
            )
        changes = desired_changes(current, desired)
        if changes:
            args = ["datastore", "update", name]
            args.extend(cli_args_for_changes(changes, KEY_MAP))
            if not module.check_mode:
                run_pbs_cli(module, args)
            changed = True

    result = {"changed": changed}
    if not module.check_mode:
        objects = pbs_json_list(module, ["datastore", "list"])
        result["object"] = next((item for item in objects if item.get("name") == name), None)
    module.exit_json(**result)


if __name__ == "__main__":
    main()
