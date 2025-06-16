# DevOps Development Container

A comprehensive DevOps development environment in a container with all essential infrastructure tools pre-installed.

## 🛠️ Included Tools

### Infrastructure & Cloud
- **Docker** + Docker Compose
- **Terraform** - Infrastructure as Code
- **kubectl** - Kubernetes CLI
- **Helm** - Kubernetes package manager
- **k9s** - Kubernetes cluster management
- **stern** - Multi-pod log tailing

### Cloud CLIs
- **AWS CLI v2** - Amazon Web Services
- **Azure CLI** - Microsoft Azure
- **Google Cloud CLI** - Google Cloud Platform

### Development Tools
- **GitHub CLI (gh)** - GitHub integration
- **Neovim** - Modern text editor
- **Git** - Version control
- **Python 3** + **uv** - Fast package management
- **Node.js** support (via base system)

### Terminal & Shell
- **Zsh** with Oh My Zsh
- **Starship** prompt
- **tmux** - Terminal multiplexer
- Modern CLI tools: **bat**, **eza**, **ripgrep**, **fd**, **fzf**

## 🚀 Quick Start

### Option 1: Management Script (Recommended)
```bash
cd devcontainers/devops

# Create and start the container
python3 devops-container.py create

# Open shell in container
python3 devops-container.py shell

# Stop the container
python3 devops-container.py stop
```

### Option 2: VS Code Dev Container
```bash
cd devcontainers/devops

# Open in VS Code (will auto-detect dev container)
code .

# VS Code will prompt to "Reopen in Container"
```

### Option 3: Docker Compose
```bash
cd devcontainers/devops

# Start with docker-compose
docker-compose up -d

# Shell into container
docker-compose exec devops zsh
```

## 📋 Available Commands

### Management Script
```bash
python3 devops-container.py create    # Create and start container
python3 devops-container.py shell     # Open shell in container
python3 devops-container.py stop      # Stop container
python3 devops-container.py remove    # Remove container
python3 devops-container.py status    # Show container status
python3 devops-container.py info      # Show container information
python3 devops-container.py build     # Build container image
```

### Inside the Container
```bash
# Kubernetes
k get pods                    # kubectl alias
kctx <context>               # Switch Kubernetes context

# Docker
dps                          # docker ps alias
dsh <container>              # Shell into container

# AWS
awsprofile <profile>         # Switch AWS profile
awsp                         # Show current AWS identity

# Terraform
tf plan                      # terraform alias
tfws <workspace>             # Switch Terraform workspace

# Git
gs                          # git status
ga .                        # git add
gc "message"                # git commit

# Python
activate                    # Activate default venv
pip install <package>       # uv pip install (fast!)
```

## 🔧 Configuration & Persistence

### Volume Mounts
The container automatically mounts:
- **Current directory** → `/home/devuser/workspace`
- **SSH keys** → `/home/devuser/.ssh` (read-only)
- **Git config** → `/home/devuser/.gitconfig` (read-only)  
- **AWS config** → `/home/devuser/.aws`
- **Kubernetes config** → `/home/devuser/.kube`

### Persistent Storage
Named volumes for:
- **devops-config** → User configurations
- **terraform-cache** → Terraform plugins and cache
- **devops-cache** → General application cache

### Customization
Edit these files to customize:
- `configs/` - Shell and tool configurations
- `scripts/setup-configs.sh` - Setup script
- `Dockerfile` - Add/remove tools
- `.devcontainer.json` - VS Code settings

## 🌍 Cross-Platform Support

The container works with:
- **Orbstack** (macOS) - Recommended
- **Docker Desktop** (macOS, Windows)
- **Docker** (Linux)
- **Podman** (Linux)

The management script auto-detects your platform and adapts accordingly.

## 🔍 Troubleshooting

### Container Won't Start
```bash
# Check Docker is running
docker info

# Rebuild the image
python3 devops-container.py build

# Check logs
docker logs devops-dev
```

### VS Code Issues
```bash
# Rebuild container from VS Code
# Command Palette > "Dev Containers: Rebuild Container"

# Or rebuild manually
docker-compose down
docker-compose build --no-cache
```

### Missing Tools
```bash
# Shell into container and install manually
python3 devops-container.py shell

# Inside container
sudo apt update && sudo apt install <tool>
```

### Permission Issues
```bash
# Fix ownership of mounted volumes
docker-compose exec devops sudo chown -R devuser:devuser /home/devuser
```

## 🎯 Usage Examples

### Terraform Workflow
```bash
# Inside container
cd workspace/my-terraform-project
terraform init
terraform plan
terraform apply
```

### Kubernetes Management
```bash
# Switch context
kctx production

# Check cluster
kubectl get nodes
k9s  # Interactive cluster management
```

### Multi-Cloud Development
```bash
# AWS
aws configure
aws s3 ls

# Azure  
az login
az account list

# GCP
gcloud auth login
gcloud projects list
```

### Docker Development
```bash
# Build and run
docker build -t myapp .
docker run -p 8080:8080 myapp

# Compose
docker-compose up -d
```

## 🔄 Integration with Host

### File Sharing
- Work directory is mounted to `/home/devuser/workspace`
- All changes persist to host filesystem
- Use any editor on host or nvim in container

### Network Access
- Container shares host network
- Access services via localhost
- Port forwarding automatic

### SSH Keys
- Host SSH keys automatically available
- Git operations use host SSH agent
- Access to private repositories

## 📚 Next Steps

1. **Customize** the container for your specific needs
2. **Add** additional tools via Dockerfile
3. **Create** project-specific containers
4. **Share** the configuration with your team
5. **Automate** with CI/CD pipelines

## 🤝 Contributing

To extend this container:
1. Edit `Dockerfile` to add tools
2. Update `scripts/setup-configs.sh` for configuration
3. Modify `.devcontainer.json` for VS Code integration
4. Test with `python3 devops-container.py build`

---

**Note**: This container is designed for development workflows. For production deployments, create minimal, specific containers for each service.