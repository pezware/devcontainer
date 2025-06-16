#!/bin/bash
# Host Bootstrap Script for macOS
# Sets up Dev Container environment with Orbstack, VS Code, and extensions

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

# Check if running on macOS
check_macos() {
    if [[ "$OSTYPE" != "darwin"* ]]; then
        log_error "This script is for macOS only. Use setup-linux.sh for Linux."
        exit 1
    fi
}

# Install Homebrew if not present
install_homebrew() {
    if ! command_exists brew; then
        log_info "Installing Homebrew..."
        /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
        
        # Add Homebrew to PATH for Apple Silicon Macs
        if [[ $(uname -m) == "arm64" ]]; then
            echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile
            eval "$(/opt/homebrew/bin/brew shellenv)"
        fi
        
        log_success "Homebrew installed successfully"
    else
        log_info "Homebrew already installed: $(brew --version | head -n1)"
    fi
}

# Install container runtime (Orbstack preferred, Docker Desktop fallback)
install_container_runtime() {
    log_info "Setting up container runtime..."
    
    # Check if Orbstack is already installed
    if command_exists orb; then
        log_success "Orbstack already installed: $(orb --version 2>/dev/null | head -n1 || echo 'version unknown')"
        return 0
    fi
    
    # Check if Docker Desktop is already installed
    if command_exists docker; then
        if docker info >/dev/null 2>&1; then
            log_success "Docker Desktop already installed and running: $(docker --version)"
            log_warning "Consider switching to Orbstack for better performance on Apple Silicon"
            return 0
        fi
    fi
    
    # Install Orbstack (recommended)
    log_info "Installing Orbstack (recommended for macOS)..."
    if brew install --cask orbstack; then
        log_success "Orbstack installed successfully"
        log_info "Starting Orbstack..."
        open -a Orbstack
        
        # Wait for Orbstack to start
        log_info "Waiting for Orbstack to start (this may take a moment)..."
        for i in {1..30}; do
            if orb list >/dev/null 2>&1; then
                log_success "Orbstack is ready!"
                break
            fi
            sleep 2
            if [ $i -eq 30 ]; then
                log_warning "Orbstack may still be starting. Please check manually."
            fi
        done
    else
        log_warning "Failed to install Orbstack, falling back to Docker Desktop..."
        log_info "Installing Docker Desktop..."
        if brew install --cask docker; then
            log_success "Docker Desktop installed successfully"
            log_info "Please start Docker Desktop manually and ensure it's running"
            log_warning "You may need to configure Docker Desktop settings for optimal performance"
        else
            log_error "Failed to install container runtime"
            return 1
        fi
    fi
}

# Install VS Code
install_vscode() {
    if command_exists code; then
        log_success "VS Code already installed: $(code --version | head -n1)"
    else
        log_info "Installing VS Code..."
        if brew install --cask visual-studio-code; then
            log_success "VS Code installed successfully"
            
            # Add code command to PATH
            if ! command_exists code; then
                log_info "Adding code command to PATH..."
                ln -sf "/Applications/Visual Studio Code.app/Contents/Resources/app/bin/code" /usr/local/bin/code 2>/dev/null || true
            fi
        else
            log_error "Failed to install VS Code"
            return 1
        fi
    fi
}

# Install VS Code extensions
install_vscode_extensions() {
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

# Install additional useful tools
install_additional_tools() {
    log_info "Installing additional development tools..."
    
    tools=(
        "git"           # Version control
        "python3"       # For management scripts
        "jq"           # JSON processing
        "curl"         # HTTP client
        "wget"         # File downloader
        "tree"         # Directory visualization
    )
    
    for tool in "${tools[@]}"; do
        if command_exists "$tool"; then
            log_info "$tool already installed"
        else
            log_info "Installing $tool..."
            if brew install "$tool"; then
                log_success "Installed $tool"
            else
                log_warning "Failed to install $tool"
            fi
        fi
    done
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
        python3 -m ensurepip --upgrade || {
            log_warning "Failed to install pip3, trying alternative method..."
            curl https://bootstrap.pypa.io/get-pip.py | python3
        }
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
    if command_exists orb; then
        if orb list >/dev/null 2>&1; then
            log_success "✓ Orbstack is working"
        else
            log_warning "⚠ Orbstack installed but not running"
            ((errors++))
        fi
    elif command_exists docker; then
        if docker info >/dev/null 2>&1; then
            log_success "✓ Docker is working"
        else
            log_warning "⚠ Docker installed but not running"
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
        log_error "✗ VS Code not found"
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
    if command_exists orb; then
        echo "   orb list  # Should show running containers"
    else
        echo "   docker ps  # Should show running containers"
    fi
    echo
    log_info "Happy coding! 🎯"
}

# Main execution
main() {
    echo "🍎 macOS Dev Container Setup"
    echo "=============================="
    
    check_macos
    install_homebrew
    install_container_runtime
    install_vscode
    install_vscode_extensions
    install_additional_tools
    install_python_dependencies
    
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