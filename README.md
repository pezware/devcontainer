# Orbstack VM Automation

Automated VM provisioning for Orbstack with development tools pre-installed using Python and cloud-init.

## 🚀 Quick Start

### 1. Interactive VM Creation
```bash
python3 quick_create.py
```

### 2. Command Line VM Creation
```bash
# Create a VM with full development tools
python3 orbstack_vm_manager.py create --name dev-vm --profile full

# Create a minimal VM
python3 orbstack_vm_manager.py create --name test-vm --profile minimal

# Create a VM with specific tools
python3 orbstack_vm_manager.py create --name custom-vm --profile minimal --tools docker terraform
```

### 3. Batch VM Creation
```bash
# Create multiple VMs in parallel
python3 orbstack_vm_manager.py create-batch --config batch_example.yaml --parallel
```

## 📋 Available Commands

### VM Management
```bash
# List all VMs
python3 orbstack_vm_manager.py list

# Start a VM
python3 orbstack_vm_manager.py start --name dev-vm

# Stop a VM
python3 orbstack_vm_manager.py stop --name dev-vm

# Destroy a VM
python3 orbstack_vm_manager.py destroy --name dev-vm

# SSH into a VM
python3 orbstack_vm_manager.py ssh --name dev-vm

# Run a command in a VM
python3 orbstack_vm_manager.py ssh --name dev-vm --command "docker ps"
```

## 🎯 VM Profiles

| Profile | Description | CPU | Memory | Tools |
|---------|-------------|-----|---------|-------|
| `minimal` | Basic VM with no tools | 2 | 2G | None |
| `full` | Complete development environment | 4 | 8G | All tools |
| `k8s-dev` | Kubernetes development | 4 | 6G | Docker, Minikube, kubectl |
| `terraform-dev` | Infrastructure as Code | 2 | 4G | Terraform, AWS CLI |
| `docker-dev` | Docker only | 2 | 4G | Docker |
| `ai-dev` | AI/ML development | 4 | 8G | Docker, Claude Code |

## 📁 Directory Structure

```
orb-init/
├── orbstack_vm_manager.py    # Main VM management module
├── cloud_init_generator.py   # Cloud-init configuration generator
├── quick_create.py          # Interactive VM creation helper
├── vm_profiles.yaml         # VM profile definitions
├── batch_example.yaml       # Example batch configuration
├── templates/
│   └── cloud-init-base.yaml # Cloud-init Jinja2 template
└── README.md               # This file
```

## 🔧 How It Works

1. **Profile Selection**: Choose a predefined VM profile or customize
2. **Cloud-Init Generation**: Creates cloud-init configuration with:
   - User setup with SSH keys
   - Package installation
   - Development tools setup script
   - Environment configuration
3. **VM Creation**: Uses `orb create` with cloud-init user data
4. **Automated Setup**: Tools are installed automatically on first boot
5. **Progress Monitoring**: Tracks installation progress

## 🎨 Customization

### Creating Custom Profiles

Edit `vm_profiles.yaml`:

```yaml
profiles:
  my-custom:
    description: "My custom environment"
    cpus: 4
    memory: "8G"
    disk: "40G"
    image: "ubuntu:22.04"
    tools:
      - docker
      - terraform
      - custom-tool
```

### Batch Configuration

Create a YAML file for multiple VMs:

```yaml
vms:
  - name: "app-server"
    profile: "docker-dev"
    cpus: 4
    memory: "8G"
    
  - name: "db-server"
    profile: "minimal"
    tools:
      - docker
    
  - name: "ci-runner"
    profile: "full"
```

## 🔑 SSH Access

VMs are configured with:
- Default user: `devuser` (sudoer without password)
- SSH keys: Multiple options:
  - **GitHub keys** (default): Fetches all public keys from `github.com/<username>.keys`
  - **Local keys**: Falls back to `~/.ssh/id_rsa.pub` if no GitHub username
  - **Custom keys**: Specify with `--ssh-keys` parameter
- Access: `orb shell <vm-name>` or `ssh devuser@<vm-ip>`

### GitHub SSH Keys Feature
```bash
# Use default GitHub user (arbeitandy)
python3 orbstack_vm_manager.py create --name dev-vm --profile full

# Use custom GitHub user
python3 orbstack_vm_manager.py create --name dev-vm --profile full --github-username your-github-username

# Use local SSH key instead
python3 orbstack_vm_manager.py create --name dev-vm --profile full --github-username "" --ssh-keys ~/.ssh/id_rsa.pub

# Multiple SSH keys (mix of GitHub and local)
python3 orbstack_vm_manager.py create --name dev-vm --profile full --ssh-keys github:user1 ~/.ssh/id_rsa.pub github:user2
```

**Note**: GitHub SSH keys are fetched from `https://github.com/<username>.keys` and all keys are added to the VM.

## 📊 State Management

VM states are tracked in `.vm_state.json`:
- Creation time
- IP addresses
- Profile used
- Current state (running, stopped, etc.)

## 🛠️ Available Tools

Tools that can be installed:
- `docker` - Container platform
- `minikube` - Local Kubernetes
- `kubectl` - Kubernetes CLI
- `terraform` - Infrastructure as Code
- `awscli` - AWS CLI v2
- `claude-code` - Anthropic's AI assistant

### 🐍 Python Development Environment

All VMs come with:
- **Python 3** with `python3-venv` support
- **uv** - Fast Python package and project manager
- **Default virtual environment** at `~/.venvs/default`
- **Pre-installed packages**: requests, rich, click, pyyaml, jinja2

#### Using the Python Environment

```bash
# The default venv is automatically activated in new shells
# Manual activation if needed
activate  # alias for: source ~/.venvs/default/bin/activate

# Create new virtual environments with uv
mkvenv myproject  # alias for: uv venv myproject

# Install packages with uv (fast!)
pip install numpy  # alias for: uv pip install numpy

# Use uv directly
uv pip list
uv pip install pandas matplotlib
uv venv new-project
```

#### Environment Variables

- `UV_SYSTEM_PYTHON=1` - Allow uv to use system Python
- `UV_VENV_DIR=$HOME/.venvs` - Default location for virtual environments
- `PATH` includes `$HOME/.local/bin` and active venv

### 🔍 Verify Python Setup

```bash
# Copy verification script to VM
orb push <vm-name> verify_python_setup.py /home/devuser/

# Run verification
orb -m <vm-name> python3 /home/devuser/verify_python_setup.py
```

## 🚨 Troubleshooting

### Check Installation Logs
```bash
# View cloud-init logs
orb -m <vm-name> cat /var/log/cloud-init-output.log

# Check if installation is complete
orb -m <vm-name> cat /var/log/cloud-init-complete
```

### Common Issues

1. **VM Creation Fails**
   - Check Orbstack is running: `orb list`
   - Verify image exists: `orb create --help`

2. **Tools Not Installing**
   - Check logs in VM: `/var/log/cloud-init-output.log`
   - Verify internet connectivity in VM

3. **SSH Access Issues**
   - Ensure SSH key exists: `ls ~/.ssh/id_rsa.pub`
   - Check VM is running: `orb list`

## 🔄 Integration with Host Tools

### Copy Setup Script to VM
```bash
# From host to VM
orb push <vm-name> arm_dev_tools_setup.py /home/devuser/

# From VM to host
orb pull <vm-name> /home/devuser/setup.log ./
```

### Sync Tools Configuration
```bash
# Update tools in existing VM
orb -m <vm-name> python3 /home/devuser/arm_dev_tools_setup.py --only docker terraform
```

## 📈 Advanced Usage

### Parallel VM Creation
```python
# Create 5 identical VMs
configs = []
for i in range(5):
    configs.append({
        "name": f"worker-{i}",
        "profile": "docker-dev"
    })

# Save as batch.yaml and run
python3 orbstack_vm_manager.py create-batch --config batch.yaml --parallel
```

### Custom Cloud-Init
```python
# Add custom commands to cloud-init
config = VMConfig(
    name="custom-vm",
    profile="minimal",
    custom_commands=[
        "echo 'Custom setup' > /etc/motd",
        "systemctl enable my-service"
    ]
)
```

## 🤝 Contributing

Feel free to extend the system:
1. Add new profiles to `vm_profiles.yaml`
2. Create custom cloud-init templates
3. Add new tools to the setup script
4. Implement additional VM management features

---

**Note**: This automation system is designed specifically for Orbstack on macOS/Linux with ARM64 support. Ensure Orbstack is installed and running before using these tools.