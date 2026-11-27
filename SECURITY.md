# Security policy

If you find a vulnerability in ansible-linux-baseline, please report it privately through GitHub's "Report a vulnerability" button on the Security tab of this repository, rather than in a public issue.

This playbook changes SSH, sudo, firewall and kernel settings as root on the hosts you point it at. Review it, run it with `--check --diff` first, and try it on one host before a group. Never commit real inventories, vault passwords or private keys: the example inventory contains placeholder keys only.
