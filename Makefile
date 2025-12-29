# Orbstack VM Automation Makefile

.PHONY: help create create-full create-k8s create-minimal create-web-terminal list destroy-all quick setup

# Default target
help:
	@echo "🚀 Orbstack VM Automation"
	@echo ""
	@echo "Quick commands:"
	@echo "  make quick              - Interactive VM creation"
	@echo "  make create-full        - Create VM with all tools"
	@echo "  make create-k8s         - Create Kubernetes dev VM"
	@echo "  make create-minimal     - Create minimal VM"
	@echo "  make create-web-terminal - Create browser-accessible terminal VM"
	@echo "  make list               - List all VMs"
	@echo "  make destroy-all        - Destroy all managed VMs"
	@echo ""
	@echo "Advanced usage:"
	@echo "  make create NAME=myvm PROFILE=full"
	@echo "  make create NAME=myvm GITHUB_USER=your-username"
	@echo "  make destroy NAME=myvm"
	@echo "  make ssh NAME=myvm"
	@echo "  make logs NAME=myvm"
	@echo "  make verify-python NAME=myvm"
	@echo "  make batch         - Create VMs from batch_example.yaml"
	@echo ""
	@echo "GitHub SSH keys:"
	@echo "  Default GitHub user: $${DEFAULT_GITHUB_USERNAME:-not set}"
	@echo "  Override with: GITHUB_USER=your-username make create-full"

# Setup dependencies
setup:
	@echo "📦 Installing dependencies..."
	@pip3 install --user pyyaml jinja2
	@chmod +x *.py
	@echo "✅ Setup complete"

# Interactive VM creation
quick: setup
	@python3 quick_create.py

# Create VM with specific profile
create: setup
	@if [ -z "$(NAME)" ]; then \
		echo "❌ Error: NAME is required. Usage: make create NAME=myvm PROFILE=full"; \
		exit 1; \
	fi
	@python3 orbstack_vm_manager.py create --name $(NAME) --profile $(or $(PROFILE),full) --github-username $(or $(GITHUB_USER),$(DEFAULT_GITHUB_USERNAME))

# Preset VM creations
create-full: setup
	@python3 orbstack_vm_manager.py create --name dev-full-$$(date +%s) --profile full --github-username $(or $(GITHUB_USER),$(DEFAULT_GITHUB_USERNAME))

create-k8s: setup
	@python3 orbstack_vm_manager.py create --name k8s-dev-$$(date +%s) --profile k8s-dev --github-username $(or $(GITHUB_USER),$(DEFAULT_GITHUB_USERNAME))

create-minimal: setup
	@python3 orbstack_vm_manager.py create --name minimal-$$(date +%s) --profile minimal --github-username $(or $(GITHUB_USER),$(DEFAULT_GITHUB_USERNAME))

create-terraform: setup
	@python3 orbstack_vm_manager.py create --name tf-dev-$$(date +%s) --profile terraform-dev --github-username $(or $(GITHUB_USER),$(DEFAULT_GITHUB_USERNAME))

create-web-terminal: setup
	@VM_NAME=web-$$(date +%s); \
	python3 orbstack_vm_manager.py create --name $$VM_NAME --profile web-terminal --github-username $(or $(GITHUB_USER),$(DEFAULT_GITHUB_USERNAME)); \
	echo ""; \
	echo "🌐 Access your web terminal at: http://$$VM_NAME.orb.local:7681"

create-web-terminal-full: setup
	@VM_NAME=webfull-$$(date +%s); \
	python3 orbstack_vm_manager.py create --name $$VM_NAME --profile web-terminal-full --github-username $(or $(GITHUB_USER),$(DEFAULT_GITHUB_USERNAME)); \
	echo ""; \
	echo "🌐 Access your web terminal at: http://$$VM_NAME.orb.local:7681"

# Batch creation
batch: setup
	@python3 orbstack_vm_manager.py create-batch --config batch_example.yaml --parallel

# List VMs
list: setup
	@python3 orbstack_vm_manager.py list

# Destroy specific VM
destroy: setup
	@if [ -z "$(NAME)" ]; then \
		echo "❌ Error: NAME is required. Usage: make destroy NAME=myvm"; \
		exit 1; \
	fi
	@python3 orbstack_vm_manager.py destroy --name $(NAME)

# Destroy all managed VMs
destroy-all: setup
	@echo "⚠️  WARNING: This will destroy all VMs managed by this tool!"
	@read -p "Are you sure? [y/N]: " confirm; \
	if [ "$$confirm" = "y" ] || [ "$$confirm" = "Y" ]; then \
		python3 orbstack_vm_manager.py list --format json | \
		jq -r '.[] | select(.state != "deleted") | .name' | \
		xargs -I {} python3 orbstack_vm_manager.py destroy --name {} --force; \
	else \
		echo "Cancelled"; \
	fi

# SSH into VM
ssh: setup
	@if [ -z "$(NAME)" ]; then \
		echo "❌ Error: NAME is required. Usage: make ssh NAME=myvm"; \
		exit 1; \
	fi
	@python3 orbstack_vm_manager.py ssh --name $(NAME)

# Run command in VM
run: setup
	@if [ -z "$(NAME)" ] || [ -z "$(CMD)" ]; then \
		echo "❌ Error: NAME and CMD are required. Usage: make run NAME=myvm CMD='docker ps'"; \
		exit 1; \
	fi
	@python3 orbstack_vm_manager.py ssh --name $(NAME) --command "$(CMD)"

# Start/stop VMs
start: setup
	@if [ -z "$(NAME)" ]; then \
		echo "❌ Error: NAME is required. Usage: make start NAME=myvm"; \
		exit 1; \
	fi
	@python3 orbstack_vm_manager.py start --name $(NAME)

stop: setup
	@if [ -z "$(NAME)" ]; then \
		echo "❌ Error: NAME is required. Usage: make stop NAME=myvm"; \
		exit 1; \
	fi
	@python3 orbstack_vm_manager.py stop --name $(NAME)

# Copy setup script to all VMs
sync-setup: setup
	@echo "📤 Syncing setup script to all VMs..."
	@python3 orbstack_vm_manager.py list --format json | \
	jq -r '.[] | select(.state == "running") | .name' | \
	xargs -I {} sh -c 'user=$$(orb -m {} whoami 2>/dev/null || echo ubuntu) && orb push {} ../arm_dev_tools_setup.py /home/$$user/'

# View logs
logs: setup
	@if [ -z "$(NAME)" ]; then \
		echo "❌ Error: NAME is required. Usage: make logs NAME=myvm"; \
		exit 1; \
	fi
	@orb -m $(NAME) tail -f /var/log/cloud-init-output.log

# Verify Python setup
verify-python: setup
	@if [ -z "$(NAME)" ]; then \
		echo "❌ Error: NAME is required. Usage: make verify-python NAME=myvm"; \
		exit 1; \
	fi
	@echo "🐍 Verifying Python setup in VM '$(NAME)'..."
	@orb push $(NAME) verify_python_setup.py /tmp/verify_python_setup.py
	@orb -m $(NAME) python3 /tmp/verify_python_setup.py

# Clean up temporary files
clean:
	@rm -rf .cloud-init/
	@rm -f .vm_state.json
	@echo "🧹 Cleaned up temporary files"