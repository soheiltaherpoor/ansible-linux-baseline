# 2. The firewall role is off until you enable it

Status: accepted

## Context

A baseline should be safe to run everywhere, and a wrong firewall rule on a remote host is a lockout. Hosts also differ: Docker and Kubernetes manage their own iptables or nftables rules, and ufw does not govern published container ports.

## Decision

`baseline_firewall_enabled` defaults to `false`. When enabled, the role allows the SSH port first, adds your extra rules, then sets default-deny for incoming and default-allow for outgoing, and only then enables ufw. The example inventory enables it for an `edge` group only.

## Consequences

- Turn it on per group and try one host first.
- On container hosts, ufw is not a complete answer; use the host or network firewall for those.
- CI does not enable the firewall (the containers have no firewall of their own to test against), so this role is covered by lint and syntax checks only.
