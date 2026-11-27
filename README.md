# ansible-linux-baseline

[![CI](https://github.com/soheiltaherpoor/ansible-linux-baseline/actions/workflows/ci.yml/badge.svg)](https://github.com/soheiltaherpoor/ansible-linux-baseline/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A small, readable security and housekeeping baseline for Debian and Ubuntu servers: admin users and keys, SSH hardening, sensible sysctl values, automatic security updates, time sync, and an optional firewall. Six roles, a handful of variables each, and a `verify.yml` that checks what is actually in effect on the host.

## Why

Every fleet grows servers that each differ a little: a password login left on, one with no time sync, one that never gets security updates. Big hardening roles fix that and break things on the way. This stays small and conservative, and it can prove what it did.

## What it sets up

| Role | Does | Notable defaults |
|---|---|---|
| `baseline_packages` | Installs a small toolset, sets the timezone, runs chrony | UTC |
| `baseline_users` | Admin users, SSH keys, sudo | key-only accounts get passwordless sudo |
| `baseline_ssh` | `sshd_config.d/00-baseline.conf` | no root login, no passwords, 3 auth tries |
| `baseline_sysctl` | `/etc/sysctl.d/90-baseline.conf` | no redirects or source routing, `rp_filter` loose, **`ip_forward` untouched** |
| `baseline_updates` | unattended-upgrades for security updates | **no automatic reboot** |
| `baseline_firewall` | ufw: deny incoming, allow SSH and what you list | **off** unless enabled |

Requires Ansible 2.14 or newer on the control node, and on the targets Python 3, `sudo` for the connecting user (the playbook uses `become`; when you connect as root, set `ansible_become: false`) and an installed `openssh-server`. Install the collections once: `ansible-galaxy collection install -r requirements.yml`.

## Quick start

```sh
git clone https://github.com/soheiltaherpoor/ansible-linux-baseline && cd ansible-linux-baseline
ansible-galaxy collection install -r requirements.yml
cp -r inventory/example inventory/prod      # edit hosts and group_vars/all.yml (your admin users and keys!)

# 1. Dry run on ONE host, keep a second SSH session open
ansible-playbook -i inventory/prod/hosts.yml --limit web-01.example.com --check --diff site.yml
# 2. Apply it
ansible-playbook -i inventory/prod/hosts.yml --limit web-01.example.com site.yml
# 3. Prove it
ansible-playbook -i inventory/prod/hosts.yml --limit web-01.example.com verify.yml
```

Run the same playbook again later: a second run reports `changed=0`. Apply one concern with tags: `--tags ssh`, `users`, `sysctl`, `updates`, `packages`, `firewall`.

## Variables

All variables are documented in `roles/*/defaults/main.yml`. The ones you will touch first:

| Variable | Default | Notes |
|---|---|---|
| `baseline_users_admins` | `[]` | List of `{name, ssh_keys, sudo_nopasswd, shell}` |
| `baseline_ssh_password_authentication` | `false` | See the lockout guard below |
| `baseline_ssh_permit_root_login` | `"no"` | or `prohibit-password` |
| `baseline_ssh_allow_users` / `_allow_groups` | `[]` | Empty means not set |
| `baseline_packages_timezone` | `UTC` | Any name in `/usr/share/zoneinfo` |
| `baseline_sysctl_settings` | see defaults | Extend with `baseline_sysctl_defaults \| combine({...})` |
| `baseline_updates_auto_reboot` | `false` | Kernel updates then wait for your next reboot |
| `baseline_firewall_enabled` | `false` | Per group, see `inventory/example/group_vars/edge.yml` |
| `baseline_firewall_allow` | `[]` | `{port, proto, from}` entries; SSH is always allowed |

## Not locking yourself out

- The SSH role refuses to disable password login unless some `authorized_keys` file with content exists for root or a user in `/home` (`baseline_ssh_lockout_guard`). It cannot prove *your* key is there, so keep a second session open the first time.
- The drop-in is named `00-baseline.conf` because sshd keeps the first value it sees; cloud images ship `50-cloud-init.conf` with password login enabled. The role fails with a message if `sshd_config` has no `Include` for the drop-in directory.
- `sshd -t` runs before sshd is restarted, so a broken configuration fails the play and leaves the running daemon alone.
- The firewall allows the SSH port before it enables ufw, and it is off unless you enable it.

## How it is tested

- `tests/static_check.py` (no Ansible needed): every YAML file parses, tasks use fully qualified module names, `copy`/`template`/`file` set modes, commands declare `changed_when`, role variables carry the role prefix, handlers exist for every `notify`, and every template renders.
- CI runs `yamllint`, `ansible-lint` and `--syntax-check`, then converges the playbook in systemd containers for Debian 12, Ubuntu 22.04 and Ubuntu 24.04, runs it **again and requires `changed=0`**, and runs `verify.yml` (effective `sshd -T` values, live sysctl values, unattended-upgrades).

## Limitations

- Debian and Ubuntu only. Other distributions are refused up front.
- The firewall role is only lint-checked in CI, and ufw does not govern ports published by Docker or Kubernetes.
- Removing a key or user from the variables does not remove it from the host.
- CI turns chrony off, because its unit refuses to start inside containers, so time sync is not covered by the converge test.
- Containers share the host kernel, so CI cannot show every sysctl taking effect the way a VM would; `verify.yml` reports what the container accepted.
- This is a conservative baseline, not a CIS or STIG profile.

## Design decisions

[docs/decisions](docs/decisions): the SSH drop-in and lockout guard, why the firewall is opt-in, why the roles stay small.

## License

MIT, see [LICENSE](LICENSE).
