# 3. Small roles, mostly core modules, defaults you can read in a minute

Status: accepted

## Context

Large community hardening roles apply hundreds of settings, many of which break real workloads (disabled IP forwarding on a Kubernetes node, strict `rp_filter` with asymmetric routing, removed protocols). People then stop using them.

## Decision

- Six small roles, each with a handful of variables, all prefixed with the role name.
- `ansible.builtin` modules wherever possible; only `ansible.posix` (authorized keys) and `community.general` (ufw) beyond that.
- Defaults are conservative and commented: `ip_forward` is never touched, `rp_filter` is loose, unattended upgrades stay on the distribution's security origins, automatic reboot is off.
- Every role is tagged, so `--tags ssh` applies one concern.
- `verify.yml` asserts the effective state on the host, and CI runs it after a converge in real containers and after a second converge that must change nothing.

## Consequences

- This is a baseline, not a compliance profile. For CIS or STIG, start from a dedicated project and use this repository as a starting point.
- Debian and Ubuntu only; other families are refused up front.
- Removing a key or a user from the variables does not remove it from the host. Revocation is an explicit, separate task.
