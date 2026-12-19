.PHONY: deps lint test test-all converge verify create destroy idempotence

# Path to the Molecule Galaxy collection requirements for this repository
REQS=molecule/default/collections/requirements.yml

# Install Ansible Galaxy collection dependencies
deps:
	ansible-galaxy collection install -r $(REQS) --force

# Run linters
yaml ?= .
lint:
	yamllint $(yaml)
	ansible-lint .

# Molecule shortcuts for this role
test:
	molecule test

test-all:
	molecule test --all

converge:
	molecule converge

verify:
	molecule verify

create:
	molecule create

destroy:
	molecule destroy

idempotence:
	molecule idempotence
