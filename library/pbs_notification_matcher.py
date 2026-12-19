#!/usr/bin/python3
from ansible.module_utils.basic import AnsibleModule
from ansible.module_utils.pbs_cli import (
    cli_args_for_changes,
    desired_changes,
    pbs_json_list,
    run_pbs_cli,
)

DOCUMENTATION = r"""
module: pbs_notification_matcher
short_description: Manage a PBS notification matcher through the local CLI
"""

KEY_MAP = {
    "comment": "comment",
    "disable": "disable",
    "expression": "expression",
    "invert-match": "invert-match",
    "match-calendar": "match-calendar",
    "match-field": "match-field",
    "match-severity": "match-severity",
    "mode": "mode",
    "target": "target",
}

ARGUMENTS = {
    "name": {"type": "str", "required": True},
    "state": {"type": "str", "choices": ["present", "absent"], "default": "present"},
    "comment": {"type": "str"},
    "disable": {"type": "bool"},
    "expression": {"type": "str"},
    "invert_match": {"type": "bool"},
    "match_calendar": {"type": "list", "elements": "str"},
    "match_field": {"type": "list", "elements": "str"},
    "match_severity": {"type": "list", "elements": "str"},
    "mode": {"type": "str", "choices": ["all", "any"]},
    "targets": {"type": "list", "elements": "str"},
}


def main():
    module = AnsibleModule(argument_spec=ARGUMENTS, supports_check_mode=True)
    params = module.params
    name = params["name"]
    objects = pbs_json_list(module, ["notification", "matcher", "list"])
    current = next((item for item in objects if item.get("name") == name), None)
    changed = False

    if params["state"] == "absent":
        if current is not None:
            if not module.check_mode:
                run_pbs_cli(module, ["notification", "matcher", "delete", name])
            changed = True
        module.exit_json(changed=changed, object=current)

    desired = {
        "comment": params["comment"],
        "disable": params["disable"],
        "expression": params["expression"],
        "invert-match": params["invert_match"],
        "match-calendar": params["match_calendar"],
        "match-field": params["match_field"],
        "match-severity": params["match_severity"],
        "mode": params["mode"],
        "target": params["targets"],
    }
    if not params["targets"]:
        module.fail_json(msg="at least one target is required for a notification matcher")

    if current is None:
        args = ["notification", "matcher", "create", name]
        args.extend(cli_args_for_changes({k: v for k, v in desired.items() if v is not None}, KEY_MAP))
        if not module.check_mode:
            run_pbs_cli(module, args)
        changed = True
    else:
        changes = desired_changes(current, desired)
        if changes:
            args = ["notification", "matcher", "update", name]
            args.extend(cli_args_for_changes(changes, KEY_MAP))
            if not module.check_mode:
                run_pbs_cli(module, args)
            changed = True

    result = {"changed": changed}
    if not module.check_mode:
        objects = pbs_json_list(module, ["notification", "matcher", "list"])
        result["object"] = next((item for item in objects if item.get("name") == name), None)
    module.exit_json(**result)


if __name__ == "__main__":
    main()
