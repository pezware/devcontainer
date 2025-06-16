#!/bin/bash
# Host Bootstrap Script for Linux
# Sets up Dev Container environment with Docker, VS Code, and extensions

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1" >&2
}

# Check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Detect Linux distribution
detect_distro() {
    if [ -f /etc/os-release ]; then
        . /etc/os-release
        DISTRO=$ID
        VERSION=$VERSION_ID
    elif [ -f /etc/redhat-release ]; then
        DISTRO="rhel"
    elif [ -f /etc/debian_version ]; then
        DISTRO="debian"
    else
        DISTRO="unknown"
    fi
    
    log_info "Detected distribution: $DISTRO"
}

# Update package manager
update_packages() {
    log_info "Updating package manager..."
    
    case $DISTRO in
        ubuntu|debian)
            sudo apt update
            ;;
        fedora)
            sudo dnf update -y
            ;;
        centos|rhel)
            sudo yum update -y
            ;;
        arch)
            sudo pacman -Sy
            ;;
        *)
            log_warning "Unknown distribution, skipping package update"
            ;;
    esac
}

# Install basic dependencies
install_dependencies() {
    log_info "Installing basic dependencies..."
    
    case $DISTRO in
        ubuntu|debian)
            sudo apt install -y \
                curl \
                wget \
                git \
                ca-certificates \
                gnupg \
                lsb-release \
                software-properties-common \
                apt-transport-https \
                python3 \
                python3-pip \
                jq \
                tree
            ;;
        fedora)
            sudo dnf install -y \
                curl \
                wget \
                git \
                ca-certificates \
                gnupg2 \
                python3 \
                python3-pip \
                jq \
                tree
            ;;
        centos|rhel)
            sudo yum install -y \
                curl \
                wget \
                git \
                ca-certificates \
                python3 \
                python3-pip \
                jq \
                tree
            ;;
        arch)
            sudo pacman -S --noconfirm \
                curl \
                wget \
                git \
                ca-certificates \
                python \
                python-pip \
                jq \
                tree
            ;;
    esac
}

# Install Docker
install_docker() {
    if command_exists docker; then
        log_success "Docker already installed: $(docker --version)"
        
        # Check if Docker is running
        if docker info >/dev/null 2>&1; then
            log_success "Docker is running"
        else
            log_info "Starting Docker service..."
            sudo systemctl start docker
            sudo systemctl enable docker
        fi
        return 0
    fi
    
    log_info "Installing Docker..."
    
    case $DISTRO in
        ubuntu|debian)
            # Add Docker's official GPG key
            curl -fsSL https://download.docker.com/linux/$DISTRO/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg
            
            # Add Docker repository
            echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/$DISTRO $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
            
            # Install Docker
            sudo apt update
            sudo apt install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
            ;;
        fedora)
            sudo dnf config-manager --add-repo https://download.docker.com/linux/fedora/docker-ce.repo
            sudo dnf install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
            ;;
        centos|rhel)
            sudo yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
            sudo yum install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
            ;;
        arch)
            sudo pacman -S --noconfirm docker docker-compose
            ;;
        *)
            log_error "Unsupported distribution for automatic Docker installation"
            log_info "Please install Docker manually from: https://docs.docker.com/get-docker/"
            return 1
            ;;
    esac
    
    # Start and enable Docker
    sudo systemctl start docker
    sudo systemctl enable docker
    
    # Add current user to docker group
    sudo usermod -aG docker "$USER"
    
    log_success "Docker installed successfully"
    log_warning "You need to log out and back in for docker group membership to take effect"
}

# Install VS Code
install_vscode() {
    if command_exists code; then
        log_success "VS Code already installed: $(code --version | head -n1)"
        return 0
    fi
    
    log_info "Installing VS Code..."
    
    case $DISTRO in
        ubuntu|debian)
            # Add Microsoft GPG key and repository
            curl -sSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor | sudo tee /usr/share/keyrings/microsoft.gpg > /dev/null
            echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/microsoft.gpg] https://packages.microsoft.com/repos/code stable main" | sudo tee /etc/apt/sources.list.d/vscode.list
            
            sudo apt update
            sudo apt install -y code
            ;;
        fedora)
            sudo rpm --import https://packages.microsoft.com/keys/microsoft.asc
            sudo sh -c 'echo -e "[code]\nname=Visual Studio Code\nbaseurl=https://packages.microsoft.com/yumrepos/vscode\nenabled=1\ngpgcheck=1\ngpgkey=https://packages.microsoft.com/keys/microsoft.asc" > /etc/yum.repos.d/vscode.repo'
            sudo dnf install -y code
            ;;
        centos|rhel)
            sudo rpm --import https://packages.microsoft.com/keys/microsoft.asc
            sudo sh -c 'echo -e "[code]\nname=Visual Studio Code\nbaseurl=https://packages.microsoft.com/yumrepos/vscode\nenabled=1\ngpgcheck=1\ngpgkey=https://packages.microsoft.com/keys/microsoft.asc" > /etc/yum.repos.d/vscode.repo'
            sudo yum install -y code
            ;;
        arch)
            # Install from AUR (requires yay or similar)
            if command_exists yay; then
                yay -S --noconfirm visual-studio-code-bin
            elif command_exists paru; then
                paru -S --noconfirm visual-studio-code-bin
            else
                log_warning "AUR helper not found. Please install VS Code manually:"
                log_info "https://aur.archlinux.org/packages/visual-studio-code-bin/"
                return 1
            fi
            ;;
        *)
            log_warning "Automatic VS Code installation not supported for this distribution"
            log_info "Please install from: https://code.visualstudio.com/download"
            return 1
            ;;
    esac
    
    log_success "VS Code installed successfully"
}

# Install VS Code extensions
install_vscode_extensions() {
    if ! command_exists code; then
        log_warning "VS Code not found, skipping extension installation"
        return 1
    fi
    
    log_info "Installing VS Code extensions..."
    
    # Essential extensions for Dev Containers
    extensions=(
        "ms-vscode-remote.remote-containers"
        "ms-vscode-remote.remote-ssh"
        "ms-vscode.remote-explorer"
        "redhat.vscode-yaml"
        "ms-azuretools.vscode-docker"
    )
    
    # Get list of installed extensions once to avoid SIGPIPE issues
    installed_extensions=$(code --list-extensions 2>/dev/null || echo "")
    
    for ext in "${extensions[@]}"; do
        # Check if extension is already installed
        if echo "$installed_extensions" | grep -q "^$ext$"; then
            log_info "Extension $ext already installed"
        else
            log_info "Installing extension: $ext"
            if code --install-extension "$ext" --force >/dev/null 2>&1; then
                log_success "Installed $ext"
            else
                log_warning "Failed to install $ext"
            fi
        fi
    done
}

# Install alternative: Podman (if Docker installation fails)
install_podman_alternative() {
    log_info "Installing Podman as Docker alternative..."
    
    case $DISTRO in
        ubuntu|debian)
            sudo apt install -y podman podman-compose
            ;;
        fedora)
            sudo dnf install -y podman podman-compose
            ;;
        centos|rhel)
            sudo yum install -y podman podman-compose
            ;;
        arch)
            sudo pacman -S --noconfirm podman podman-compose
            ;;
    esac
    
    # Enable Podman socket for Docker API compatibility
    systemctl --user enable --now podman.socket
    
    # Create Docker alias for compatibility
    echo 'alias docker=podman' >> ~/.bashrc
    echo 'alias docker-compose=podman-compose' >> ~/.bashrc
    
    log_success "Podman installed as Docker alternative"
    log_info "Podman socket enabled for Docker API compatibility"
}

# Install Python dependencies for VM management scripts
install_python_dependencies() {
    log_info "Checking Python dependencies for VM management..."
    
    # Check if we're in a virtual environment
    if [[ -n "$VIRTUAL_ENV" ]]; then
        log_info "Virtual environment detected: $VIRTUAL_ENV"
        log_warning "Python packages should be installed in your virtual environment"
        echo
        echo "To install required packages, run:"
        echo "  pip install -r requirements.txt"
        echo
        echo "Or install individually:"
        echo "  pip install jinja2 pyyaml rich"
        echo
        return 0
    fi
    
    # For system Python, check if packages are already available
    local missing_packages=()
    local packages=("jinja2" "yaml" "rich")
    local package_names=("jinja2" "pyyaml" "rich")
    
    for i in "${!packages[@]}"; do
        if ! python3 -c "import ${packages[$i]}" 2>/dev/null; then
            missing_packages+=("${package_names[$i]}")
        fi
    done
    
    if [ ${#missing_packages[@]} -eq 0 ]; then
        log_success "All Python dependencies are already installed"
        return 0
    fi
    
    log_info "Missing Python packages: ${missing_packages[*]}"
    log_info "Installing to user site-packages..."
    
    # Ensure pip is installed
    if ! command_exists pip3; then
        log_info "Installing pip3..."
        case $DISTRO in
            ubuntu|debian)
                sudo apt install -y python3-pip
                ;;
            fedora)
                sudo dnf install -y python3-pip
                ;;
            centos|rhel)
                sudo yum install -y python3-pip
                ;;
            arch)
                sudo pacman -S --noconfirm python-pip
                ;;
        esac
    fi
    
    # Install missing packages
    for package in "${missing_packages[@]}"; do
        log_info "Installing Python package: $package"
        if pip3 install --user "$package" >/dev/null 2>&1; then
            log_success "Installed $package"
        else
            log_warning "Failed to install $package"
        fi
    done
    
    echo
    log_info "Note: If you use virtual environments, install packages there instead:"
    echo "  pip install -r requirements.txt"
}

# Verify installation
verify_installation() {
    log_info "Verifying installation..."
    
    local errors=0
    
    # Check container runtime
    if command_exists docker; then
        if docker info >/dev/null 2>&1; then
            log_success "✓ Docker is working"
        else
            log_warning "⚠ Docker installed but not accessible (may need to log out/in)"
            # Try with sudo
            if sudo docker info >/dev/null 2>&1; then
                log_info "Docker works with sudo - user needs to be added to docker group"
            else
                ((errors++))
            fi
        fi
    elif command_exists podman; then
        if podman info >/dev/null 2>&1; then
            log_success "✓ Podman is working"
        else
            log_warning "⚠ Podman installed but not working"
            ((errors++))
        fi
    else
        log_error "✗ No container runtime found"
        ((errors++))
    fi
    
    # Check VS Code
    if command_exists code; then
        log_success "✓ VS Code is installed"
        
        # Check Dev Containers extension
        if code --list-extensions | grep -q "ms-vscode-remote.remote-containers"; then
            log_success "✓ Dev Containers extension is installed"
        else
            log_warning "⚠ Dev Containers extension not found"
            ((errors++))
        fi
    else
        log_warning "⚠ VS Code not found"
        ((errors++))
    fi
    
    # Check Python
    if command_exists python3; then
        log_success "✓ Python 3 is available: $(python3 --version)"
    else
        log_warning "⚠ Python 3 not found"
        ((errors++))
    fi
    
    if [ $errors -eq 0 ]; then
        log_success "🎉 All components verified successfully!"
        return 0
    else
        log_warning "⚠ $errors issues found. Please review the warnings above."
        return 1
    fi
}

# Show usage instructions
show_next_steps() {
    echo
    log_success "🚀 Setup complete! Next steps:"
    echo
    
    # Check if user needs to log out
    if ! docker info >/dev/null 2>&1 && command_exists docker; then
        log_warning "⚠ Important: Log out and back in for Docker group membership to take effect"
        echo
    fi
    
    echo "1. Test your setup:"
    echo "   cd devcontainers/devops"
    echo "   code .  # Opens in VS Code"
    echo "   # VS Code will prompt to 'Reopen in Container'"
    echo
    echo "2. Or use the management script:"
    echo "   python3 devops-container.py create"
    echo "   python3 devops-container.py shell"
    echo
    echo "3. Verify container runtime:"
    if command_exists docker; then
        echo "   docker ps  # Should show running containers"
    elif command_exists podman; then
        echo "   podman ps  # Should show running containers"
    fi
    echo
    log_info "Happy coding! 🐧"
}

# Install Kubernetes tools (optional)
install_kubernetes_tools() {
    log_info "Would you like to install Kubernetes tools (minikube, kubectl)?"
    read -p "Install Kubernetes tools? [y/N]: " -n 1 -r
    echo
    
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        log_info "Skipping Kubernetes tools installation"
        return 0
    fi
    
    log_info "Installing Kubernetes tools..."
    
    # Install kubectl
    log_info "Installing kubectl..."
    curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
    sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl
    rm kubectl
    
    # Install minikube
    log_info "Installing minikube..."
    curl -LO https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64
    sudo install minikube-linux-amd64 /usr/local/bin/minikube
    rm minikube-linux-amd64
    
    log_success "Kubernetes tools installed successfully"
    log_info "Start minikube with: minikube start --driver=docker"
}

# Main execution
main() {
    echo "🐧 Linux Dev Container Setup"
    echo "============================="
    
    detect_distro
    update_packages
    install_dependencies
    
    if ! install_docker; then
        log_warning "Docker installation failed, trying Podman..."
        install_podman_alternative
    fi
    
    install_vscode
    install_vscode_extensions
    install_python_dependencies
    
    # Optional: Install Kubernetes tools
    install_kubernetes_tools
    
    if verify_installation; then
        show_next_steps
    else
        echo
        log_warning "Setup completed with some issues. Please review and resolve manually."
        exit 1
    fi
}

# Run main function
main "$@"