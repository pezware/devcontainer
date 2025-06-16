# Development Environment Automation

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Platform](https://img.shields.io/badge/platform-Linux%20%7C%20macOS%20%7C%20Windows-lightgrey.svg)](https://github.com/YOUR_USERNAME/devcontainer-automation)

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

## ⚙️ Configuration

### First-time Setup
```bash
# Copy example configuration files
cp config.example.yaml config.yaml
cp .env.example .env

# Edit config.yaml and .env with your settings
# At minimum, set your GitHub username for SSH key fetching
```

### Environment Variables
- `DEFAULT_GITHUB_USERNAME` - Your GitHub username for SSH key fetching and VM user creation
- `MOUNT_AWS_CONFIG` - Whether to mount AWS config (security consideration)
- `MOUNT_KUBE_CONFIG` - Whether to mount Kubernetes config (security consideration)

### VM User Configuration
- By default, the VM user is created from your GitHub username (sanitized for Unix compatibility)
- Falls back to 'ubuntu' if no GitHub username is provided
- Can be overridden with explicit `--user` flag or in config files

## 🚀 Quick Start

### Option 1: Bootstrap Your Host Machine
```bash
# Universal bootstrap (auto-detects platform)
python3 bootstrap/bootstrap.py

# Linux with Kubernetes support
./bootstrap/setup-linux.sh  # Will prompt for minikube installation

# Direct tool installation (cross-platform)
python3 configs/arm_dev_tools_setup.py --only docker minikube kubectl
```

### Option 2: Orbstack VM Creation (macOS)
```bash
# Interactive VM creation
python3 quick_create.py

# Command line VM creation
python3 orbstack_vm_manager.py create --name dev-vm --profile full

# Batch VM creation
python3 orbstack_vm_manager.py create-batch --config batch_example.yaml --parallel
```

### Option 3: Dev Container (All Platforms)
```bash
cd devcontainers/devops
code .  # VS Code will prompt to open in container

# Or use the management script
python3 devops-container.py create
python3 devops-container.py shell
```

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              Your Development Machine                     │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  ┌─────────────────┐  ┌──────────────────┐  ┌────────────────────────┐ │
│  │    VS Code      │  │  Python Scripts   │  │   Bootstrap Scripts    │ │
│  │ + Dev Container │  │ • vm_manager.py   │  │ • bootstrap.py         │ │
│  │   Extension     │  │ • quick_create.py │  │ • setup-{platform}.sh  │ │
│  └────────┬────────┘  │ • devops-container│  └───────────┬────────────┘ │
│           │           └────────┬───────────┘              │              │
│           │                    │                          │              │
├───────────┼────────────────────┼──────────────────────────┼──────────────┤
│           │                    │                          │              │
│  ┌────────▼─────────┬──────────▼───────────┬─────────────▼────────────┐ │
│  │                  │                      │                          │ │
│  │  Option 1:       │  Option 2:           │  Option 3:               │ │
│  │  Dev Container   │  Orbstack VMs        │  Native Kubernetes       │ │
│  │                  │  (macOS only)        │  (All platforms)         │ │
│  ├──────────────────┼──────────────────────┼──────────────────────────┤ │
│  │                  │                      │                          │ │
│  │  ┌────────────┐  │  ┌────────────────┐  │  ┌────────────────────┐  │ │
│  │  │   Docker   │  │  │    Orbstack    │  │  │  Docker/Podman     │  │ │
│  │  └─────┬──────┘  │  └───────┬────────┘  │  └─────────┬──────────┘  │ │
│  │        │         │          │           │            │             │ │
│  │  ┌─────▼──────┐  │  ┌───────▼────────┐  │  ┌─────────▼──────────┐  │ │
│  │  │ Container  │  │  │   Ubuntu VM    │  │  │    Minikube       │  │ │
│  │  │ • DevOps   │  │  │ • cloud-init   │  │  │  • Local K8s      │  │ │
│  │  │ • Tools    │  │  │ • Dev tools    │  │  │  • Multi-node     │  │ │
│  │  │ • Config   │  │  │ • Docker/K8s   │  │  │  • LoadBalancer   │  │ │
│  │  └────────────┘  │  └────────────────┘  │  └──────────────────┘  │ │
│  │                  │                      │                          │ │
│  └──────────────────┴──────────────────────┴──────────────────────────┘ │
│                                                                           │
│  Storage & Persistence:                                                   │
│  ┌─────────────────────────────────────────────────────────────────────┐ │
│  │ • Workspace mounted from host                                       │ │
│  │ • Named volumes for configs (devops-config, terraform-cache)        │ │
│  │ • SSH keys and Git config shared (read-only)                        │ │
│  └─────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
```

## 🖥️ Platform Support

| Platform | Container Runtime | Kubernetes | Method |
|----------|------------------|------------|--------|
| **macOS** | Orbstack/Docker | Orbstack VMs, Minikube | Bootstrap + VMs |
| **Linux** | Docker/Podman | Minikube, K3s | Bootstrap + Native |
| **Windows** | Docker Desktop | Minikube | WSL2 + Bootstrap |

### Linux with Minikube Only
```bash
# Install prerequisites
sudo apt update && sudo apt install -y curl wget

# Run tool installer directly
python3 configs/arm_dev_tools_setup.py --only docker minikube kubectl

# Start minikube
minikube start --driver=docker

# Verify
kubectl get nodes
```

## 🔄 Development Workflows

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           Development Workflows                           │
└─────────────────────────────────────────────────────────────────────────┘

1. Local Development with Dev Container:
   ┌──────────┐     ┌──────────────┐     ┌─────────────┐
   │  Host    │────▶│   VS Code    │────▶│ Dev Container│
   │  Files   │     │ .devcontainer│     │   Running    │
   └──────────┘     └──────────────┘     └─────────────┘

2. Kubernetes Development with Minikube:
   ┌──────────┐     ┌──────────────┐     ┌─────────────┐     ┌──────────┐
   │  kubectl │────▶│   Minikube   │────▶│ K8s Cluster │────▶│   Pods   │
   │  helm    │     │   (Docker)   │     │   Running   │     │ Services │
   └──────────┘     └──────────────┘     └─────────────┘     └──────────┘

3. VM-based Development with Orbstack:
   ┌──────────┐     ┌──────────────┐     ┌─────────────┐     ┌──────────┐
   │  Python  │────▶│  cloud-init  │────▶│ Orbstack VM │────▶│   Tools  │
   │  Scripts │     │  user-data   │     │   Created   │     │ Installed│
   └──────────┘     └──────────────┘     └─────────────┘     └──────────┘
```

## 📋 Available Commands

### VM Management (Orbstack - macOS)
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
- Default user: Auto-generated from GitHub username (e.g., `johnsmith` from `john-smith`)
- Fallback user: `ubuntu` if no GitHub username provided
- SSH keys: Multiple options:
  - **GitHub keys** (default): Fetches all public keys from `github.com/<username>.keys`
  - **Local keys**: Falls back to `~/.ssh/id_rsa.pub` if no GitHub username
  - **Custom keys**: Specify with `--ssh-keys` parameter
- Access: `orb shell <vm-name>` or `ssh <username>@<vm-ip>`

### GitHub SSH Keys Feature
```bash
# Use default GitHub user from environment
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

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for details on our code of conduct and the process for submitting pull requests.

## 🔒 Security

For security concerns, please review [SECURITY.md](SECURITY.md) for our security policy and how to report vulnerabilities.

## 🙏 Acknowledgments

- [Orbstack](https://orbstack.dev/) for lightweight VM management on macOS
- [Minikube](https://minikube.sigs.k8s.io/) for local Kubernetes development
- [VS Code Dev Containers](https://code.visualstudio.com/docs/devcontainers/containers) for containerized development

## 📚 Resources

- [Documentation Wiki](https://github.com/YOUR_USERNAME/devcontainer-automation/wiki)
- [Issue Tracker](https://github.com/YOUR_USERNAME/devcontainer-automation/issues)
- [Discussions](https://github.com/YOUR_USERNAME/devcontainer-automation/discussions)

---

**Note**: Remember to update `YOUR_USERNAME` references and set your `DEFAULT_GITHUB_USERNAME` in the configuration files before using.