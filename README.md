# Development Environment Automation

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Platform](https://img.shields.io/badge/platform-Linux%20%7C%20macOS%20%7C%20Windows-lightgrey.svg)](https://github.com/pezware/devcontainer)

Cross-platform development environment automation with support for multiple container runtimes and Kubernetes distributions.

## 🌟 Features

- **🐳 Multiple Runtime Support**
  - Orbstack VMs (macOS) - Lightweight VM management with cloud-init
  - Docker + Minikube - Local Kubernetes for all platforms  
  - Dev Containers - VS Code integrated development environments

- **🚀 Quick Setup**
  - One-command bootstrap for your platform
  - Automated tool installation
  - Pre-configured development environments

- **🔧 Flexible Configuration**
  - YAML-based VM profiles
  - Environment variable support
  - Customizable tool selection

- **🔒 Security First**
  - No hardcoded secrets
  - Configurable mount points
  - Read-only SSH key mounting

## 🚀 Quick Start

### Understanding the Options
- **OrbStack VMs**: Full Ubuntu VMs with cloud-init provisioning (macOS only)
- **Dev Containers**: Docker-based development environments (all platforms)
- **Bootstrap**: Install tools directly on your host machine

### Prerequisites
```bash
# Clone the repository
git clone https://github.com/pezware/devcontainer.git
cd devcontainer

# Install Python dependencies
pip install -r requirements.txt

# Copy and configure settings
cp config.example.yaml config.yaml
# Edit config.yaml to set your GitHub username
```

### Option 1: Bootstrap Your Host Machine
```bash
# Universal bootstrap (auto-detects platform)
python3 bootstrap/bootstrap.py
```

### Option 2: Create Orbstack VMs (macOS)
```bash
# Quick interactive creation
python3 quick_create.py

# Create with specific profile
python3 orbstack_vm_manager.py create --name dev-vm --profile full

# SSH into the VM
python3 orbstack_vm_manager.py ssh --name dev-vm
# Or simply: orb shell dev-vm
```

### Option 3: Use Dev Containers (Docker-based, All Platforms)
```bash
# Method 1: VS Code Dev Container (recommended)
code devcontainers/devops  # VS Code will prompt to open in container

# Method 2: Standalone Docker container (run from project root)
python3 devcontainers/devops/devops-container.py create  # Build and create container
python3 devcontainers/devops/devops-container.py shell   # Enter the container
```

## 🎯 VM Profiles

| Profile | Description | CPU* | Memory* | Tools |
|---------|-------------|------|---------|-------|
| `minimal` | Basic VM with no tools | 2 | 2G | None |
| `full` | Complete development environment | 2 | 4G | All tools |
| `k8s-dev` | Kubernetes development | 2 | 3G | Docker, Minikube, kubectl |
| `terraform-dev` | Infrastructure as Code | 2 | 4G | Terraform, AWS CLI |
| `docker-dev` | Docker only | 2 | 4G | Docker |
| `ai-dev` | AI/ML development | 2 | 4G | Docker, Claude Code |

*Note: OrbStack uses a shared resource model. CPU/Memory values are used by Minikube when installed.

## 📋 VM Management Commands

### Basic Operations
```bash
# List all VMs
python3 orbstack_vm_manager.py list

# Start/stop VMs
python3 orbstack_vm_manager.py start --name dev-vm
python3 orbstack_vm_manager.py stop --name dev-vm

# SSH into VM
python3 orbstack_vm_manager.py ssh --name dev-vm
# Or use: orb shell dev-vm

# Destroy VM
python3 orbstack_vm_manager.py destroy --name dev-vm
```

### Advanced Operations
```bash
# Run command in VM
python3 orbstack_vm_manager.py ssh --name dev-vm --command "docker ps"

# Batch creation
python3 orbstack_vm_manager.py create-batch --config batch.yaml --parallel
```

## 🔧 Configuration

### Environment Variables
- `DEFAULT_GITHUB_USERNAME` - Your GitHub username for SSH key fetching and VM user creation
- `MOUNT_AWS_CONFIG` - Whether to mount AWS config (security consideration)
- `MOUNT_KUBE_CONFIG` - Whether to mount Kubernetes config (security consideration)

### SSH Access
VMs are configured with:
- Default user: Auto-generated from GitHub username (e.g., `johnsmith` from `john-smith`)
- SSH keys: Fetched from `github.com/<username>.keys`
- Access: `orb shell <vm-name>` or `ssh <username>@<vm-ip>`

## 📊 Resource Management

### OrbStack Global Resources
```bash
# Check current limits
orb config show

# Set memory limit (in MiB)
orb config set memory_mib 6000  # 6GB

# Set CPU limit (100 = 1 CPU)
orb config set cpu 400  # 4 CPUs

# Restart to apply
orb shutdown && orb
```

### Minikube Resources
Minikube automatically uses CPU/Memory values from VM profiles:
- Resource config saved to `~/.vm_resources.conf`
- Adjust manually: `minikube start --cpus 2 --memory 4096`

## 🛠️ Available Tools

- `docker` - Container platform
- `minikube` - Local Kubernetes
- `kubectl` - Kubernetes CLI
- `terraform` - Infrastructure as Code
- `awscli` - AWS CLI v2
- `claude-code` - Anthropic's AI assistant

## 🐍 Python Environment

All VMs include:
- Python 3 with venv support
- uv - Fast Python package manager
- Default venv at `~/.venvs/default`
- Pre-installed: requests, rich, click, pyyaml, jinja2

```bash
# In VM
activate  # Activate default venv
pip install numpy  # Uses uv for fast installation
```

## 🏗️ Architecture

```
devcontainer/
├── bootstrap/               # Platform-specific setup scripts
│   ├── bootstrap.py        # Universal bootstrap
│   ├── setup-macos.sh     # macOS setup
│   ├── setup-linux.sh     # Linux setup
│   └── setup-windows.ps1  # Windows setup
├── configs/                # Configuration files
│   └── arm_dev_tools_setup.py  # Tool installation script
├── devcontainers/          # VS Code dev containers
│   └── devops/            # DevOps container
├── templates/              # Cloud-init templates
├── orbstack_vm_manager.py  # Main VM management
├── cloud_init_generator.py # Cloud-init generation
├── quick_create.py        # Interactive VM creation
├── vm_profiles.yaml       # VM profile definitions
├── config.example.yaml    # Example configuration
└── requirements.txt       # Python dependencies
```

## 🎨 Customization

### Custom VM Profiles
Edit `vm_profiles.yaml`:
```yaml
profiles:
  my-custom:
    description: "Custom environment"
    cpus: 2
    memory: "4G"
    image: "ubuntu:24.04"
    tools:
      - docker
      - terraform
```

### Batch VM Creation
Create `batch.yaml`:
```yaml
vms:
  - name: "web-server"
    profile: "docker-dev"
  - name: "db-server"
    profile: "minimal"
```

Run: `python3 orbstack_vm_manager.py create-batch --config batch.yaml`

## 🤝 Contributing

Contributions are welcome! Feel free to:
1. Add new profiles to `vm_profiles.yaml`
2. Create custom cloud-init templates
3. Add new tools to the setup script
4. Implement additional VM management features

Please read [CONTRIBUTING.md](CONTRIBUTING.md) for details on our code of conduct and the process for submitting pull requests.

## 🔒 Security

For security concerns, please review [SECURITY.md](SECURITY.md) for our security policy and how to report vulnerabilities.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Orbstack](https://orbstack.dev/) for lightweight VM management on macOS
- [Minikube](https://minikube.sigs.k8s.io/) for local Kubernetes development
- [VS Code Dev Containers](https://code.visualstudio.com/docs/devcontainers/containers) for containerized development

## 📚 Resources

- [GitHub Repository](https://github.com/pezware/devcontainer)
- [Issue Tracker](https://github.com/pezware/devcontainer/issues)
- [Discussions](https://github.com/pezware/devcontainer/discussions)
- [Documentation Wiki](https://github.com/pezware/devcontainer/wiki)