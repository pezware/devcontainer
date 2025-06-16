#!/usr/bin/env python3
"""
Universal Bootstrap Script for Dev Container Environment
Auto-detects platform and runs appropriate setup script
"""

import sys
import platform
import subprocess
import argparse
from pathlib import Path


class Colors:
    """ANSI color codes for terminal output"""
    RED = '\033[0;31m'
    GREEN = '\033[0;32m'
    YELLOW = '\033[1;33m'
    BLUE = '\033[0;34m'
    NC = '\033[0m'  # No Color


def log_info(message: str):
    """Log info message"""
    print(f"{Colors.BLUE}[INFO]{Colors.NC} {message}")


def log_success(message: str):
    """Log success message"""
    print(f"{Colors.GREEN}[SUCCESS]{Colors.NC} {message}")


def log_warning(message: str):
    """Log warning message"""
    print(f"{Colors.YELLOW}[WARNING]{Colors.NC} {message}")


def log_error(message: str):
    """Log error message"""
    print(f"{Colors.RED}[ERROR]{Colors.NC} {message}", file=sys.stderr)


def detect_platform():
    """Detect the current platform"""
    system = platform.system().lower()

    if system == "darwin":
        return "macos"
    if system == "linux":
        return "linux"
    if system == "windows":
        return "windows"
    return "unknown"


def check_prerequisites():
    """Check basic prerequisites"""
    log_info("Checking prerequisites...")

    # Check if we have internet connectivity
    try:
        import urllib.request
        urllib.request.urlopen('https://www.google.com', timeout=5)
        log_success("Internet connectivity verified")
    except Exception:
        log_warning("Internet connectivity check failed")
        return False

    return True


def run_platform_script(platform_name: str, script_args: list = None):
    """Run the platform-specific setup script"""
    script_dir = Path(__file__).parent
    script_args = script_args or []

    if platform_name == "macos":
        script_path = script_dir / "setup-macos.sh"
        cmd = ["bash", str(script_path)] + script_args
    elif platform_name == "linux":
        script_path = script_dir / "setup-linux.sh"
        cmd = ["bash", str(script_path)] + script_args
    elif platform_name == "windows":
        script_path = script_dir / "setup-windows.ps1"
        # Add script arguments for PowerShell
        ps_args = []
        for arg in script_args:
            if arg.startswith("--"):
                ps_args.append(f"-{arg[2:].replace('-', '')}")
            else:
                ps_args.append(arg)
        cmd = ["powershell", "-ExecutionPolicy", "Bypass", "-File", str(script_path)] + ps_args
    else:
        log_error(f"Unsupported platform: {platform_name}")
        return False

    if not script_path.exists():
        log_error(f"Setup script not found: {script_path}")
        return False

    log_info(f"Running {platform_name} setup script...")
    try:
        result = subprocess.run(cmd, check=True)
        return result.returncode == 0
    except subprocess.CalledProcessError as e:
        log_error(f"Setup script failed with exit code {e.returncode}")
        return False
    except FileNotFoundError:
        log_error(f"Could not execute setup script. Command not found: {cmd[0]}")
        return False


def check_devcontainer_readiness():
    """Check if the system is ready for Dev Containers"""
    log_info("Checking Dev Container readiness...")

    checks = {
        "container_runtime": False,
        "vscode": False,
        "devcontainer_extension": False
    }

    # Check container runtime
    for runtime in ["docker", "podman", "orb"]:
        try:
            result = subprocess.run([runtime, "--version"],
                                  capture_output=True, check=True)
            log_success(f"Container runtime found: {runtime}")
            checks["container_runtime"] = True
            break
        except (subprocess.CalledProcessError, FileNotFoundError):
            continue
    
    # Also check for minikube (as it can use various drivers)
    if not checks["container_runtime"]:
        try:
            result = subprocess.run(["minikube", "version"],
                                  capture_output=True, check=True)
            log_warning("Minikube found but no container runtime detected")
            log_info("Install Docker or Podman for minikube to work properly")
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass

    if not checks["container_runtime"]:
        log_warning("No container runtime found")

    # Check VS Code
    try:
        result = subprocess.run(["code", "--version"],
                              capture_output=True, check=True)
        log_success("VS Code found")
        checks["vscode"] = True

        # Check Dev Containers extension
        result = subprocess.run(["code", "--list-extensions"],
                              capture_output=True, check=True)
        extensions = result.stdout.decode()
        if "ms-vscode-remote.remote-containers" in extensions:
            log_success("Dev Containers extension found")
            checks["devcontainer_extension"] = True
        else:
            log_warning("Dev Containers extension not found")
    except (subprocess.CalledProcessError, FileNotFoundError):
        log_warning("VS Code not found")

    # Summary
    ready_count = sum(checks.values())
    total_count = len(checks)

    if ready_count == total_count:
        log_success("🎉 System is ready for Dev Containers!")
        return True
    else:
        log_warning(f"System readiness: {ready_count}/{total_count}")
        return False


def show_manual_steps(platform_name: str):
    """Show manual installation steps if automatic setup fails"""
    log_info("Manual installation steps:")

    if platform_name == "macos":
        print("""
macOS Manual Setup:
1. Install Homebrew: /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
2. Install Orbstack: brew install --cask orbstack
3. Install VS Code: brew install --cask visual-studio-code
4. Install Dev Containers extension in VS Code
""")
    elif platform_name == "linux":
        print("""
Linux Manual Setup:
1. Install Docker: https://docs.docker.com/get-docker/
2. Add user to docker group: sudo usermod -aG docker $USER
3. Install VS Code: https://code.visualstudio.com/download
4. Install Dev Containers extension in VS Code
""")
    elif platform_name == "windows":
        print("""
Windows Manual Setup:
1. Enable WSL2: dism.exe /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart
2. Install Docker Desktop: https://www.docker.com/products/docker-desktop/
3. Install VS Code: https://code.visualstudio.com/download
4. Install Dev Containers extension in VS Code
""")


def main():
    """Main execution function"""
    parser = argparse.ArgumentParser(description="Bootstrap Dev Container Environment")
    parser.add_argument("--platform", choices=["macos", "linux", "windows"],
                       help="Force specific platform (auto-detected if not specified)")
    parser.add_argument("--check-only", action="store_true",
                       help="Only check readiness, don't install anything")
    parser.add_argument("--skip-wsl", action="store_true",
                       help="Skip WSL2 setup on Windows")
    parser.add_argument("--force", action="store_true",
                       help="Force reinstallation of components")

    args = parser.parse_args()

    # Platform detection
    platform_name = args.platform or detect_platform()

    print("🚀 Dev Container Environment Bootstrap")
    print("=" * 40)
    print(f"Platform: {platform_name}")
    print()

    # Check prerequisites
    if not check_prerequisites():
        log_error("Prerequisites check failed")
        sys.exit(1)

    # Check-only mode
    if args.check_only:
        if check_devcontainer_readiness():
            sys.exit(0)
        else:
            sys.exit(1)

    # Unsupported platform
    if platform_name == "unknown":
        log_error("Unsupported platform detected")
        show_manual_steps("linux")  # Default to Linux instructions
        sys.exit(1)

    # Prepare script arguments
    script_args = []
    if args.skip_wsl:
        script_args.append("--skip-wsl")
    if args.force:
        script_args.append("--force")

    # Run platform-specific setup
    if run_platform_script(platform_name, script_args):
        log_success("Platform setup completed successfully")

        # Final readiness check
        if check_devcontainer_readiness():
            log_success("🎉 Bootstrap complete! Your system is ready for Dev Containers.")
        else:
            log_warning("Bootstrap completed but system may not be fully ready")
            log_info("Try logging out and back in, then run: python3 bootstrap.py --check-only")
    else:
        log_error("Platform setup failed")
        show_manual_steps(platform_name)
        sys.exit(1)


if __name__ == "__main__":
    main()
-n 

