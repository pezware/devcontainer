#!/usr/bin/env python3
"""
Quick VM creation helper script
"""

import os
import sys
import subprocess
from pathlib import Path

# Add parent directory to import the main setup script
sys.path.append(str(Path(__file__).parent.parent))

def main():
    print("🚀 Orbstack VM Quick Creator")
    print("=" * 40)

    # Get VM name
    vm_name = input("Enter VM name (e.g., dev-vm): ").strip()
    if not vm_name:
        print("❌ VM name is required")
        return

    # Show available profiles
    print("\nAvailable profiles:")
    profiles = [
        ("1", "minimal", "Basic VM with no tools"),
        ("2", "full", "All development tools"),
        ("3", "k8s-dev", "Kubernetes development"),
        ("4", "terraform-dev", "Terraform & AWS"),
        ("5", "docker-dev", "Docker only"),
        ("6", "ai-dev", "AI/ML with Claude Code"),
        ("7", "web-terminal", "Browser-accessible terminal (ttyd)"),
        ("8", "web-terminal-full", "Full dev env with browser terminal"),
    ]

    for num, name, desc in profiles:
        print(f"  {num}. {name:<20} - {desc}")

    profile_choice = input("\nSelect profile (1-8) [2]: ").strip() or "2"

    try:
        profile_idx = int(profile_choice) - 1
        profile = profiles[profile_idx][1]
    except (ValueError, IndexError):
        print("❌ Invalid profile selection")
        return

    # Optional: custom tools
    custom_tools = input("\nAdditional tools (comma-separated, or press Enter to skip): ").strip()

    # GitHub username for SSH keys
    default_user = os.environ.get('DEFAULT_GITHUB_USERNAME', 'github-username')
    github_user = input(f"\nGitHub username for SSH keys [{default_user}]: ").strip() or default_user

    # Build command
    cmd = [
        'python3', str(Path(__file__).parent / 'orbstack_vm_manager.py'),
        'create',
        '--name', vm_name,
        '--profile', profile,
        '--github-username', github_user
    ]

    if custom_tools:
        tools = [t.strip() for t in custom_tools.split(',')]
        cmd.extend(['--tools'] + tools)

    # Create the VM
    print(f"\n🔨 Creating VM '{vm_name}' with profile '{profile}'...")
    print(f"Command: {' '.join(cmd)}")

    try:
        subprocess.run(cmd, check=True)
        print(f"\n✅ VM '{vm_name}' created successfully!")
        print(f"\n📝 To access your VM:")
        print(f"   CLI: orb shell {vm_name}")

        # Show web terminal URL if web-terminal profile was selected
        if 'web-terminal' in profile:
            print(f"   Browser: http://{vm_name}.orb.local:7681")
    except subprocess.CalledProcessError:
        print("\n❌ Failed to create VM")
        return 1

    return 0

if __name__ == "__main__":
    sys.exit(main())

