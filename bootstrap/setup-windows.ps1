# Host Bootstrap Script for Windows
# Sets up Dev Container environment with WSL2, Docker Desktop, VS Code, and extensions

param(
    [switch]$SkipWSL = $false,
    [switch]$Force = $false
)

# Colors for output
$ErrorActionPreference = "Stop"

function Write-ColoredOutput {
    param(
        [string]$Message,
        [string]$Type = "Info"
    )
    
    switch ($Type) {
        "Info" { Write-Host "[INFO] $Message" -ForegroundColor Cyan }
        "Success" { Write-Host "[SUCCESS] $Message" -ForegroundColor Green }
        "Warning" { Write-Host "[WARNING] $Message" -ForegroundColor Yellow }
        "Error" { Write-Host "[ERROR] $Message" -ForegroundColor Red }
    }
}

# Check if running as Administrator
function Test-Administrator {
    $currentUser = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($currentUser)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

# Check if command exists
function Test-Command {
    param([string]$Command)
    try {
        Get-Command $Command -ErrorAction Stop | Out-Null
        return $true
    }
    catch {
        return $false
    }
}

# Install Chocolatey
function Install-Chocolatey {
    if (Test-Command "choco") {
        Write-ColoredOutput "Chocolatey already installed: $(choco --version)" "Success"
        return
    }
    
    Write-ColoredOutput "Installing Chocolatey..." "Info"
    Set-ExecutionPolicy Bypass -Scope Process -Force
    [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072
    iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))
    
    # Refresh environment variables
    $env:PATH = [System.Environment]::GetEnvironmentVariable("PATH", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("PATH", "User")
    
    Write-ColoredOutput "Chocolatey installed successfully" "Success"
}

# Enable WSL2
function Enable-WSL2 {
    if ($SkipWSL) {
        Write-ColoredOutput "Skipping WSL2 setup as requested" "Warning"
        return
    }
    
    Write-ColoredOutput "Checking WSL2 status..." "Info"
    
    # Check if WSL is already enabled
    $wslFeature = Get-WindowsOptionalFeature -Online -FeatureName Microsoft-Windows-Subsystem-Linux
    $vmFeature = Get-WindowsOptionalFeature -Online -FeatureName VirtualMachinePlatform
    
    $needsRestart = $false
    
    if ($wslFeature.State -ne "Enabled") {
        Write-ColoredOutput "Enabling WSL feature..." "Info"
        Enable-WindowsOptionalFeature -Online -FeatureName Microsoft-Windows-Subsystem-Linux -NoRestart
        $needsRestart = $true
    }
    
    if ($vmFeature.State -ne "Enabled") {
        Write-ColoredOutput "Enabling Virtual Machine Platform..." "Info"
        Enable-WindowsOptionalFeature -Online -FeatureName VirtualMachinePlatform -NoRestart
        $needsRestart = $true
    }
    
    if ($needsRestart) {
        Write-ColoredOutput "WSL2 features enabled. A restart may be required." "Warning"
    }
    
    # Download and install WSL2 kernel update
    Write-ColoredOutput "Downloading WSL2 kernel update..." "Info"
    $kernelUrl = "https://wslstorestorage.blob.core.windows.net/wslblob/wsl_update_x64.msi"
    $kernelPath = "$env:TEMP\wsl_update_x64.msi"
    
    try {
        Invoke-WebRequest -Uri $kernelUrl -OutFile $kernelPath
        Start-Process -FilePath $kernelPath -ArgumentList "/quiet" -Wait
        Write-ColoredOutput "WSL2 kernel update installed" "Success"
    }
    catch {
        Write-ColoredOutput "Failed to install WSL2 kernel update: $($_.Exception.Message)" "Warning"
    }
    
    # Set WSL2 as default version
    try {
        wsl --set-default-version 2
        Write-ColoredOutput "WSL2 set as default version" "Success"
    }
    catch {
        Write-ColoredOutput "Could not set WSL2 as default (may need restart)" "Warning"
    }
}

# Install Ubuntu on WSL2
function Install-Ubuntu {
    if ($SkipWSL) {
        return
    }
    
    Write-ColoredOutput "Checking for Ubuntu installation..." "Info"
    
    $wslList = wsl --list --verbose 2>$null
    if ($wslList -match "Ubuntu") {
        Write-ColoredOutput "Ubuntu already installed in WSL" "Success"
        return
    }
    
    Write-ColoredOutput "Installing Ubuntu from Microsoft Store..." "Info"
    try {
        # Install Ubuntu 24.04 LTS
        winget install Canonical.Ubuntu.2404 --accept-source-agreements --accept-package-agreements
        Write-ColoredOutput "Ubuntu installed. Please set up your user account in Ubuntu." "Success"
        Write-ColoredOutput "Run 'ubuntu2404.exe' to complete setup" "Info"
    }
    catch {
        Write-ColoredOutput "Failed to install Ubuntu automatically. Please install from Microsoft Store." "Warning"
    }
}

# Install Docker Desktop
function Install-DockerDesktop {
    if (Test-Command "docker") {
        Write-ColoredOutput "Docker already installed: $(docker --version)" "Success"
        return
    }
    
    Write-ColoredOutput "Installing Docker Desktop..." "Info"
    try {
        choco install docker-desktop -y
        Write-ColoredOutput "Docker Desktop installed successfully" "Success"
        Write-ColoredOutput "Please start Docker Desktop and enable WSL2 integration" "Info"
    }
    catch {
        Write-ColoredOutput "Failed to install Docker Desktop via Chocolatey" "Warning"
        Write-ColoredOutput "Please download from: https://www.docker.com/products/docker-desktop/" "Info"
    }
}

# Install VS Code
function Install-VSCode {
    if (Test-Command "code") {
        Write-ColoredOutput "VS Code already installed: $(code --version | Select-Object -First 1)" "Success"
        return
    }
    
    Write-ColoredOutput "Installing VS Code..." "Info"
    try {
        choco install vscode -y
        
        # Refresh PATH
        $env:PATH = [System.Environment]::GetEnvironmentVariable("PATH", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("PATH", "User")
        
        Write-ColoredOutput "VS Code installed successfully" "Success"
    }
    catch {
        Write-ColoredOutput "Failed to install VS Code via Chocolatey" "Warning"
        Write-ColoredOutput "Please download from: https://code.visualstudio.com/" "Info"
    }
}

# Install VS Code extensions
function Install-VSCodeExtensions {
    if (!(Test-Command "code")) {
        Write-ColoredOutput "VS Code not found, skipping extension installation" "Warning"
        return
    }
    
    Write-ColoredOutput "Installing VS Code extensions..." "Info"
    
    $extensions = @(
        "ms-vscode-remote.remote-containers",
        "ms-vscode-remote.remote-wsl",
        "ms-vscode.remote-explorer",
        "redhat.vscode-yaml",
        "ms-azuretools.vscode-docker"
    )
    
    foreach ($ext in $extensions) {
        $installedExtensions = code --list-extensions
        if ($installedExtensions -contains $ext) {
            Write-ColoredOutput "Extension $ext already installed" "Info"
        }
        else {
            Write-ColoredOutput "Installing extension: $ext" "Info"
            try {
                code --install-extension $ext --force
                Write-ColoredOutput "Installed $ext" "Success"
            }
            catch {
                Write-ColoredOutput "Failed to install $ext" "Warning"
            }
        }
    }
}

# Install additional tools
function Install-AdditionalTools {
    Write-ColoredOutput "Installing additional tools..." "Info"
    
    $tools = @(
        "git",
        "python3",
        "curl",
        "wget",
        "jq"
    )
    
    foreach ($tool in $tools) {
        if (Test-Command $tool) {
            Write-ColoredOutput "$tool already installed" "Info"
        }
        else {
            Write-ColoredOutput "Installing $tool..." "Info"
            try {
                choco install $tool -y
                Write-ColoredOutput "Installed $tool" "Success"
            }
            catch {
                Write-ColoredOutput "Failed to install $tool" "Warning"
            }
        }
    }
}

# Install Python dependencies for VM management scripts
function Install-PythonDependencies {
    Write-ColoredOutput "Installing Python dependencies for VM management..." "Info"
    
    # Check if pip is available
    if (!(Test-Command "pip3")) {
        if (!(Test-Command "pip")) {
            Write-ColoredOutput "pip not found, trying to install..." "Warning"
            python -m ensurepip --upgrade
        }
    }
    
    # Install required Python packages
    $pythonPackages = @(
        "jinja2",    # Template engine for cloud-init
        "pyyaml",    # YAML parsing for configurations
        "rich"       # Better terminal output
    )
    
    foreach ($package in $pythonPackages) {
        Write-ColoredOutput "Installing Python package: $package" "Info"
        try {
            if (Test-Command "pip3") {
                pip3 install --user $package 2>$null
            }
            else {
                pip install --user $package 2>$null
            }
            Write-ColoredOutput "Installed $package" "Success"
        }
        catch {
            Write-ColoredOutput "Failed to install $package" "Warning"
        }
    }
}

# Verify installation
function Test-Installation {
    Write-ColoredOutput "Verifying installation..." "Info"
    
    $errors = 0
    
    # Check WSL2
    if (!$SkipWSL) {
        try {
            $wslVersion = wsl --status 2>$null
            if ($wslVersion -match "version 2") {
                Write-ColoredOutput "✓ WSL2 is available" "Success"
            }
            else {
                Write-ColoredOutput "⚠ WSL2 status unclear" "Warning"
                $errors++
            }
        }
        catch {
            Write-ColoredOutput "✗ WSL2 not working" "Error"
            $errors++
        }
    }
    
    # Check Docker
    if (Test-Command "docker") {
        Write-ColoredOutput "✓ Docker is installed" "Success"
    }
    else {
        Write-ColoredOutput "✗ Docker not found" "Error"
        $errors++
    }
    
    # Check VS Code
    if (Test-Command "code") {
        Write-ColoredOutput "✓ VS Code is installed" "Success"
        
        # Check Dev Containers extension
        $extensions = code --list-extensions
        if ($extensions -contains "ms-vscode-remote.remote-containers") {
            Write-ColoredOutput "✓ Dev Containers extension is installed" "Success"
        }
        else {
            Write-ColoredOutput "⚠ Dev Containers extension not found" "Warning"
            $errors++
        }
    }
    else {
        Write-ColoredOutput "✗ VS Code not found" "Error"
        $errors++
    }
    
    # Check Python
    if (Test-Command "python" -or Test-Command "python3") {
        $pythonCmd = if (Test-Command "python3") { "python3" } else { "python" }
        $pythonVersion = & $pythonCmd --version 2>&1
        Write-ColoredOutput "✓ Python is available: $pythonVersion" "Success"
    }
    else {
        Write-ColoredOutput "⚠ Python not found" "Warning"
        $errors++
    }
    
    if ($errors -eq 0) {
        Write-ColoredOutput "🎉 All components verified successfully!" "Success"
        return $true
    }
    else {
        Write-ColoredOutput "⚠ $errors issues found. Please review the warnings above." "Warning"
        return $false
    }
}

# Show next steps
function Show-NextSteps {
    Write-Host ""
    Write-ColoredOutput "🚀 Setup complete! Next steps:" "Success"
    Write-Host ""
    
    if (!$SkipWSL) {
        Write-Host "1. Complete Ubuntu setup:"
        Write-Host "   - Run 'ubuntu2204.exe' if not done already"
        Write-Host "   - Create a user account"
        Write-Host ""
    }
    
    Write-Host "2. Configure Docker Desktop:"
    Write-Host "   - Start Docker Desktop"
    Write-Host "   - Enable WSL2 integration in Settings > Resources > WSL Integration"
    Write-Host ""
    
    Write-Host "3. Test your setup:"
    Write-Host "   cd devcontainers\devops"
    Write-Host "   code .  # Opens in VS Code"
    Write-Host "   # VS Code will prompt to 'Reopen in Container'"
    Write-Host ""
    
    Write-Host "4. Or use WSL2 + management script:"
    Write-Host "   wsl"
    Write-Host "   cd /mnt/c/path/to/devcontainers/devops"
    Write-Host "   python3 devops-container.py create"
    Write-Host ""
    
    Write-ColoredOutput "Happy coding! 🪟" "Info"
}

# Main execution
function Main {
    Write-Host "🪟 Windows Dev Container Setup"
    Write-Host "==============================="
    
    if (!(Test-Administrator)) {
        Write-ColoredOutput "This script requires administrator privileges. Please run as Administrator." "Error"
        exit 1
    }
    
    try {
        Install-Chocolatey
        Enable-WSL2
        Install-Ubuntu
        Install-DockerDesktop
        Install-VSCode
        Install-VSCodeExtensions
        Install-AdditionalTools
        Install-PythonDependencies
        
        if (Test-Installation) {
            Show-NextSteps
        }
        else {
            Write-Host ""
            Write-ColoredOutput "Setup completed with some issues. Please review and resolve manually." "Warning"
            exit 1
        }
    }
    catch {
        Write-ColoredOutput "Setup failed: $($_.Exception.Message)" "Error"
        exit 1
    }
}

# Run main function
Main