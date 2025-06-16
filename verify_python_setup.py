#!/usr/bin/env python3
"""
Verify Python development environment setup in VM
"""

import os
import sys
import subprocess
from pathlib import Path


def check_command(cmd: str) -> tuple[bool, str]:
    """Check if a command exists and get its version"""
    try:
        result = subprocess.run([cmd, '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            return True, result.stdout.strip()
        else:
            return False, "Not found"
    except FileNotFoundError:
        return False, "Not found"


def check_python_env():
    """Check Python environment setup"""
    print("🐍 Python Environment Check")
    print("=" * 40)
    
    # Check Python version
    print(f"Python version: {sys.version}")
    
    # Check if venv module is available
    try:
        import venv
        print("✓ python3-venv is installed")
    except ImportError:
        print("✗ python3-venv is NOT installed")
    
    # Check uv
    uv_exists, uv_version = check_command('uv')
    if uv_exists:
        print(f"✓ uv is installed: {uv_version}")
    else:
        print("✗ uv is NOT installed")
    
    # Check environment variables
    print("\n📋 Environment Variables:")
    env_vars = {
        'UV_SYSTEM_PYTHON': os.environ.get('UV_SYSTEM_PYTHON', 'Not set'),
        'UV_VENV_DIR': os.environ.get('UV_VENV_DIR', 'Not set'),
        'VIRTUAL_ENV': os.environ.get('VIRTUAL_ENV', 'Not set'),
    }
    
    for var, value in env_vars.items():
        print(f"  {var}: {value}")
    
    # Check default virtual environment
    default_venv = Path.home() / '.venvs' / 'default'
    if default_venv.exists():
        print(f"\n✓ Default venv exists at: {default_venv}")
        
        # Check if it's activated
        if os.environ.get('VIRTUAL_ENV') == str(default_venv):
            print("✓ Default venv is currently activated")
        else:
            print("ℹ️  Default venv exists but not activated")
            print("   Run 'activate' or 'source ~/.venvs/default/bin/activate'")
    else:
        print(f"\n✗ Default venv not found at: {default_venv}")
    
    # Check installed packages in default venv
    if default_venv.exists():
        print("\n📦 Packages in default venv:")
        pip_path = default_venv / 'bin' / 'pip'
        if pip_path.exists():
            result = subprocess.run([str(pip_path), 'list'], capture_output=True, text=True)
            if result.returncode == 0:
                packages = result.stdout.strip().split('\n')[2:]  # Skip header lines
                for pkg in packages[:10]:  # Show first 10 packages
                    print(f"  {pkg}")
                if len(packages) > 10:
                    print(f"  ... and {len(packages) - 10} more packages")
        else:
            print("  ✗ pip not found in venv")
    
    # Check PATH
    print(f"\n🛤️  PATH includes:")
    path_dirs = os.environ.get('PATH', '').split(':')
    important_dirs = [
        str(Path.home() / '.local' / 'bin'),
        str(Path.home() / '.venvs' / 'default' / 'bin'),
    ]
    
    for dir_path in important_dirs:
        if dir_path in path_dirs:
            print(f"  ✓ {dir_path}")
        else:
            print(f"  ✗ {dir_path} (missing)")
    
    print("\n✅ Python environment check complete!")


if __name__ == "__main__":
    check_python_env()