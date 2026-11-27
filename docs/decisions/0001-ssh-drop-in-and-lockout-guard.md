# 1. SSH hardening through a 00-* drop-in, with a lockout guard

Status: accepted

## Context

Editing `/etc/ssh/sshd_config` in place fights the package manager and other tools. Debian 11+ and Ubuntu 20.04+ read `/etc/ssh/sshd_config.d/*.conf`, but sshd keeps the first value it sees for most options, and cloud images ship files such as `50-cloud-init.conf` with `PasswordAuthentication yes`. A drop-in named `99-hardening.conf` would silently lose.

The most expensive mistake a baseline can make is disabling password login on a host with no working key.

## Decision

- The role writes `/etc/ssh/sshd_config.d/00-baseline.conf`, so it is read first.
- It stops with a clear message if `sshd_config` has no `Include` for the drop-in directory, instead of writing a file that is ignored.
- Before disabling password login it requires at least one non-empty `authorized_keys` for root or a user under `/home`. The users role runs first, so keys installed in the same run count.
- `sshd -t` validates the whole configuration after the drop-in is written and before the handler restarts sshd. A broken file therefore fails the run while the running daemon is untouched.
- `verify.yml` checks `sshd -T`, the effective configuration, not the file.
- The port is not managed. Changing it interacts with socket activation on Ubuntu and with firewalls, and is better done deliberately.

## Consequences

- The guard cannot prove that your key is the one in the file. Keep a second session open the first time you run it on a host.
- On a failed validation the drop-in stays on disk; fix it and run again.
