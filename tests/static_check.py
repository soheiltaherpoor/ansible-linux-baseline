#!/usr/bin/env python3
"""Cheap checks that need no Ansible: YAML parses, templates render, house rules hold.

This does not replace ansible-lint or a real converge (CI runs both); it catches typos
before you push.
"""
import glob
import os
import sys

import jinja2
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FQCN_PREFIXES = ("ansible.builtin.", "ansible.posix.", "community.general.", "community.docker.")
KEYWORDS = {
    "name", "when", "register", "loop", "loop_control", "notify", "vars", "tags", "become",
    "changed_when", "failed_when", "check_mode", "block", "rescue", "always", "with_items",
    "ignore_errors", "no_log", "delegate_to", "run_once", "environment", "listen", "args",
    "retries", "delay", "until", "diff", "become_user", "throttle", "timeout",
}
errors = []


def err(msg):
    errors.append(msg)


def load(path):
    with open(path, encoding="utf-8") as f:
        try:
            return yaml.safe_load(f)
        except yaml.YAMLError as e:
            err("%s: invalid YAML: %s" % (os.path.relpath(path, ROOT), e))


def tasks_of(data):
    for t in data or []:
        if not isinstance(t, dict):
            continue
        yield t
        for key in ("block", "rescue", "always"):
            if key in t:
                yield from tasks_of(t[key])


def check_task(rel, t, role=None):
    if "name" not in t:
        err("%s: task without a name: %r" % (rel, t))
        return
    name = t["name"]
    if not name[0].isupper():
        err("%s: task name should start with a capital letter: %r" % (rel, name))
    mods = [k for k in t if k not in KEYWORDS]
    if len(mods) != 1:
        err("%s: %r: expected exactly one module key, got %s" % (rel, name, mods))
        return
    mod = mods[0]
    if not mod.startswith(FQCN_PREFIXES):
        err("%s: %r: module %r is not fully qualified" % (rel, name, mod))
    if mod in ("ansible.builtin.copy", "ansible.builtin.template", "ansible.builtin.file"):
        a = t[mod]
        state = a.get("state") if isinstance(a, dict) else None
        if isinstance(a, dict) and state not in ("absent", "link") and "mode" not in a:
            err("%s: %r: %s without an explicit mode" % (rel, name, mod))
    if mod == "ansible.builtin.command" and "changed_when" not in t and "creates" not in str(t[mod]):
        err("%s: %r: command without changed_when" % (rel, name))
    if role and "register" in t and not t["register"].startswith(role + "_"):
        err("%s: %r: registered variable %r should start with %r" % (rel, name, t["register"], role + "_"))


def main():
    for path in glob.glob(os.path.join(ROOT, "**", "*.yml"), recursive=True):
        if "/.git/" in path:
            continue
        load(path)

    notify_targets, handler_names = set(), set()
    for role_dir in sorted(glob.glob(os.path.join(ROOT, "roles", "*"))):
        role = os.path.basename(role_dir)
        for sub in ("tasks", "handlers"):
            for path in glob.glob(os.path.join(role_dir, sub, "*.yml")):
                rel = os.path.relpath(path, ROOT)
                for t in tasks_of(load(path)):
                    check_task(rel, t, role if sub == "tasks" else None)
                    if sub == "handlers":
                        handler_names.add(t.get("name"))
                    if "notify" in t:
                        n = t["notify"]
                        notify_targets.update(n if isinstance(n, list) else [n])
        data = load(os.path.join(role_dir, "defaults", "main.yml")) or {}
        for var in data:
            if not var.startswith(role + "_"):
                err("roles/%s/defaults/main.yml: variable %r should start with %r" % (role, var, role + "_"))
    for n in notify_targets - handler_names:
        err("notify target without a handler: %r" % n)

    for path in glob.glob(os.path.join(ROOT, "*.yml")):
        data = load(path)
        if os.path.basename(path) in ("site.yml", "verify.yml"):
            for play in data:
                for t in tasks_of(play.get("tasks", []) + play.get("pre_tasks", [])):
                    check_task(os.path.basename(path), t)

    # Render every template with the role defaults and a stub for Ansible's own variables.
    for tpl in glob.glob(os.path.join(ROOT, "roles", "*", "templates", "*.j2")):
        role = tpl.split(os.sep)[-3]
        defaults = load(os.path.join(ROOT, "roles", role, "defaults", "main.yml")) or {}
        ctx = dict(defaults)
        if role == "baseline_sysctl":
            ctx["baseline_sysctl_settings"] = ctx["baseline_sysctl_defaults"]
        ctx["ansible_managed"] = "Ansible managed"
        env = jinja2.Environment(undefined=jinja2.StrictUndefined, keep_trailing_newline=True,
                                 trim_blocks=True, lstrip_blocks=True)
        env.filters["bool"] = lambda v: v is True or str(v).lower() in ("true", "yes", "1")
        # Ansible's template module enables trim_blocks by default; lstrip_blocks is off, so render both.
        for lstrip in (False, True):
            env.lstrip_blocks = lstrip
            try:
                out = env.from_string(open(tpl, encoding="utf-8").read()).render(**ctx)
            except jinja2.TemplateError as e:
                err("%s: template error: %s" % (os.path.relpath(tpl, ROOT), e))
                continue
            if "{{" in out or "{%" in out:
                err("%s: unrendered Jinja in output" % os.path.relpath(tpl, ROOT))
        if "sshd" in tpl or "ssh" in role:
            ctx2 = dict(ctx, baseline_ssh_allow_users=["a", "b"], baseline_ssh_allow_groups=["g"])
            out = env.from_string(open(tpl, encoding="utf-8").read()).render(**ctx2)
            if "AllowUsers a b" not in out or "AllowGroups g" not in out:
                err("ssh template: AllowUsers/AllowGroups not rendered")
            if "PasswordAuthentication no" not in env.from_string(open(tpl, encoding="utf-8").read()).render(**ctx):
                err("ssh template: password authentication should default to no")

    if errors:
        print("\n".join("FAIL " + e for e in errors))
        return 1
    print("static checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
