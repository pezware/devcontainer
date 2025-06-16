# Host Bootstrap Scripts

Automated setup scripts to prepare your host machine for Dev Container development across different platforms.

## 🎯 What These Scripts Do

The bootstrap scripts install and configure everything needed for containerized development:
- **Container Runtime** (Orbstack/Docker/Podman)
- **Kubernetes** (Optional - Minikube for local development)
- **VS Code** with Dev Containers extension
- **Platform-specific tools** and dependencies
- **Verification** of proper setup

## 🚀 Quick Start

### Universal Bootstrap (Recommended)
```bash
# Auto-detects your platform and runs appropriate setup
python3 bootstrap.py

# Check if your system is already ready
python3 bootstrap.py --check-only
```

### Platform-Specific Scripts

#### macOS
```bash
./setup-macos.sh
```

#### Linux
```bash
./setup-linux.sh
```

#### Windows (PowerShell as Administrator)
```powershell
.\setup-windows.ps1
```

## 📋 Platform Requirements

### macOS
- **Installs**: Homebrew, Orbstack (preferred) or Docker Desktop, VS Code
- **Requirements**: macOS 10.15+ (Catalina or later)
- **Supports**: Intel and Apple Silicon Macs

### Linux
- **Installs**: Docker CE, VS Code, extensions
- **Optional**: Minikube + kubectl for Kubernetes development
- **Supports**: Ubuntu, Debian, Fedora, CentOS, Arch Linux
- **Fallback**: Podman if Docker installation fails

### Windows
- **Installs**: WSL2, Ubuntu, Docker Desktop, VS Code
- **Requirements**: Windows 10 version 2004+ or Windows 11
- **Requires**: Administrator privileges

## 🔧 Command Options

### Universal Bootstrap
```bash
python3 bootstrap.py [OPTIONS]

Options:
  --platform {macos,linux,windows}  Force specific platform
  --check-only                      Only check readiness
  --skip-wsl                       Skip WSL2 setup (Windows)
  --force                          Force reinstallation
```

### Platform Scripts
```bash
# macOS - no additional options
./setup-macos.sh

# Linux - no additional options  
./setup-linux.sh

# Windows - PowerShell parameters
.\setup-windows.ps1 [-SkipWSL] [-Force]
```

## 📊 What Gets Installed

### Core Components
| Component | macOS | Linux | Windows |
|-----------|-------|-------|---------|
| **Container Runtime** | Orbstack* | Docker CE | Docker Desktop |
| **VS Code** | ✅ | ✅ | ✅ |
| **Dev Containers Ext** | ✅ | ✅ | ✅ |
| **Git** | ✅ | ✅ | ✅ |
| **Python 3** | ✅ | ✅ | ✅ |

*Orbstack is preferred on macOS for better performance

### Additional Tools
- **jq** - JSON processor
- **curl/wget** - HTTP clients
- **tree** - Directory visualization

### Platform-Specific
- **macOS**: Homebrew package manager
- **Linux**: Platform-native packages (apt, dnf, pacman)
- **Windows**: WSL2, Ubuntu distribution, Chocolatey

## 🔍 Verification

All scripts include verification steps that check:
- ✅ Container runtime is working
- ✅ VS Code is installed
- ✅ Dev Containers extension is active
- ✅ Python 3 is available
- ✅ Basic tools are functional

## 🚨 Troubleshooting

### Common Issues

#### macOS
```bash
# If Orbstack installation fails
brew install --cask docker  # Fallback to Docker Desktop

# If Homebrew installation fails
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

#### Linux
```bash
# If Docker group permission issue
sudo usermod -aG docker $USER
# Then log out and back in

# If VS Code installation fails
# Download manually from: https://code.visualstudio.com/download
```

#### Windows
```powershell
# If WSL2 kernel update fails
# Download manually from: https://aka.ms/wsl2kernel

# If Docker Desktop doesn't start
# Check WSL2 integration in Docker settings
```

### Manual Verification
```bash
# Check container runtime
docker --version
docker ps

# Or for Orbstack
orb --version
orb list

# Check VS Code
code --version
code --list-extensions | grep remote-containers

# Check Dev Container readiness
python3 bootstrap.py --check-only
```

## 🎛️ Advanced Usage

### Custom Installation
```bash
# Skip specific components
# Edit the platform script to comment out unwanted sections

# Use different container runtime
# Modify the script to install Podman instead of Docker
```

### CI/CD Integration
```bash
# Automated setup in CI
python3 bootstrap.py --platform linux --check-only
if [ $? -ne 0 ]; then
    python3 bootstrap.py --platform linux --force
fi
```

### Docker-in-Docker Alternative
```bash
# For environments where Docker-in-Docker is restricted
# The scripts can be modified to use Podman or remote Docker
```

## 🔄 After Installation

### Next Steps
1. **Restart terminal/shell** for PATH changes
2. **Log out and back in** (Linux) for Docker group membership
3. **Start container runtime** if not auto-started
4. **Test Dev Container**:
   ```bash
   cd devcontainers/devops
   code .  # Should prompt to open in container
   ```

### Development Workflow
```bash
# Daily workflow
cd your-project/devcontainers/devops
code .  # Opens in Dev Container

# Or use management script
python3 devops-container.py create
python3 devops-container.py shell
```

## 🐳 Container Runtime Options

### For Different Use Cases
- **General Development**: Docker or Podman
- **macOS Development**: Orbstack (recommended) or Docker Desktop
- **Kubernetes Development**: Docker + Minikube
- **Lightweight VMs**: Orbstack (macOS only)

### Kubernetes Setup
```bash
# During Linux bootstrap, you'll be prompted for Kubernetes tools
./bootstrap/setup-linux.sh

# Or install directly
python3 configs/arm_dev_tools_setup.py --only docker minikube kubectl

# Start local cluster
minikube start --driver=docker
```

## 🆘 Getting Help

### If Bootstrap Fails
1. **Check the logs** - scripts show detailed output
2. **Run check-only** - `python3 bootstrap.py --check-only`
3. **Manual installation** - follow platform-specific guides
4. **Platform documentation** - check official Docker/VS Code docs

### Manual Installation Links
- **Docker**: https://docs.docker.com/get-docker/
- **VS Code**: https://code.visualstudio.com/download
- **Dev Containers**: https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers
- **Orbstack**: https://orbstack.dev/
- **Minikube**: https://minikube.sigs.k8s.io/docs/start/

## 📝 Contributing

To extend the bootstrap scripts:
1. **Add new tools** to the platform scripts
2. **Update verification** in `bootstrap.py`
3. **Test on clean systems** before submitting
4. **Update documentation** to reflect changes

---

**Note**: These scripts are designed for development environments. For production deployments, use minimal, security-hardened configurations.