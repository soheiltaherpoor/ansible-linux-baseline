INV ?= inventory/example/hosts.yml

.PHONY: check lint syntax apply verify
check:
	python3 tests/static_check.py

lint:
	yamllint .
	ansible-lint

syntax:
	ansible-playbook -i $(INV) --syntax-check site.yml
	ansible-playbook -i $(INV) --syntax-check verify.yml

# Dry run first, always:  make apply INV=... LIMIT=web-01.example.com
apply:
	ansible-playbook -i $(INV) $(if $(LIMIT),--limit $(LIMIT)) --check --diff site.yml
	@echo "Dry run done. Run without --check:  ansible-playbook -i $(INV) $(if $(LIMIT),--limit $(LIMIT)) site.yml"

verify:
	ansible-playbook -i $(INV) $(if $(LIMIT),--limit $(LIMIT)) verify.yml
