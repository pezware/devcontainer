#!/usr/bin/env python3
"""
DevOps Container Management Tool
Manage DevOps development containers with cross-platform support
"""

import os
import sys
import json
import subprocess
import argparse
import platform
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass


@dataclass
class ContainerConfig:
    """Configuration for the DevOps container"""
    name: str = "devops-dev"
    image: str = "devops-container:latest"
    workspace: str = ""
    mounts: List[str] = None
    ports: List[str] = None
    env_vars: Dict[str, str] = None


class Platform:
    """Platform detection and abstraction"""
    
    @staticmethod
    def detect() -> str:
        """Detect the container platform"""
        # Check for Orbstack
        if Platform._command_exists('orb'):
            try:
                subprocess.run(['orb', 'list'], capture_output=True, check=True)
                return 'orbstack'
            except subprocess.CalledProcessError:
                pass
        
        # Check for Docker
        if Platform._command_exists('docker'):
            try:
                subprocess.run(['docker', 'info'], capture_output=True, check=True)
                return 'docker'
            except subprocess.CalledProcessError:
                pass
        
        # Check for Podman
        if Platform._command_exists('podman'):
            try:
                subprocess.run(['podman', 'info'], capture_output=True, check=True)
                return 'podman'
            except subprocess.CalledProcessError:
                pass
        
        return 'unknown'
    
    @staticmethod
    def _command_exists(command: str) -> bool:
        """Check if a command exists"""
        from shutil import which
        return which(command) is not None


class ContainerBackend:
    """Abstract container backend"""
    
    def __init__(self, config: ContainerConfig):
        self.config = config
    
    def build(self) -> bool:
        """Build the container image"""
        raise NotImplementedError
    
    def run(self) -> bool:
        """Run the container"""
        raise NotImplementedError
    
    def shell(self) -> bool:
        """Open shell in container"""
        raise NotImplementedError
    
    def stop(self) -> bool:
        """Stop the container"""
        raise NotImplementedError
    
    def status(self) -> str:
        """Get container status"""
        raise NotImplementedError
    
    def remove(self) -> bool:
        """Remove the container"""
        raise NotImplementedError


class OrbstackBackend(ContainerBackend):
    """Orbstack-specific container backend"""
    
    def build(self) -> bool:
        """Build using Docker but run with Orbstack"""
        return self._run_command(['docker', 'build', '-t', self.config.image, '.'])
    
    def run(self) -> bool:
        """Run container with Orbstack"""
        cmd = self._build_run_command()
        return self._run_command(cmd, detach=True)
    
    def shell(self) -> bool:
        """Shell into running container"""
        # Try orb shell first, fallback to docker exec
        if self._container_exists_in_orb():
            return self._run_command(['orb', 'shell', self.config.name], interactive=True)
        else:
            return self._run_command([
                'docker', 'exec', '-it', self.config.name, '/bin/zsh'
            ], interactive=True)
    
    def stop(self) -> bool:
        """Stop the container"""
        return self._run_command(['docker', 'stop', self.config.name])
    
    def status(self) -> str:
        """Get container status"""
        try:
            result = subprocess.run([
                'docker', 'inspect', '--format={{.State.Status}}', self.config.name
            ], capture_output=True, text=True, check=True)
            return result.stdout.strip()
        except subprocess.CalledProcessError:
            return 'not found'
    
    def remove(self) -> bool:
        """Remove the container"""
        return self._run_command(['docker', 'rm', '-f', self.config.name])
    
    def _container_exists_in_orb(self) -> bool:
        """Check if container is managed by Orbstack"""
        try:
            result = subprocess.run(['orb', 'list'], capture_output=True, text=True, check=True)
            return self.config.name in result.stdout
        except subprocess.CalledProcessError:
            return False
    
    def _build_run_command(self) -> List[str]:
        """Build the docker run command"""
        cmd = [
            'docker', 'run', '-d',
            '--name', self.config.name,
            '--hostname', self.config.name,
        ]
        
        # Add mounts
        mounts = self._get_default_mounts()
        for mount in mounts:
            cmd.extend(['-v', mount])
        
        # Add environment variables
        env_vars = self._get_default_env_vars()
        for key, value in env_vars.items():
            cmd.extend(['-e', f'{key}={value}'])
        
        # Add Docker socket for Docker-in-Docker
        cmd.extend(['-v', '/var/run/docker.sock:/var/run/docker.sock'])
        
        # Add the image
        cmd.append(self.config.image)
        
        # Keep container running
        cmd.extend(['tail', '-f', '/dev/null'])
        
        return cmd
    
    def _get_default_mounts(self) -> List[str]:
        """Get default volume mounts"""
        home = Path.home()
        workspace = self.config.workspace or str(Path.cwd())
        
        mounts = [
            f'{workspace}:/home/devuser/workspace',
            f'{home}/.ssh:/home/devuser/.ssh:ro',
        ]
        
        # Optional mounts (only if they exist)
        optional_mounts = [
            (f'{home}/.gitconfig', '/home/devuser/.gitconfig:ro'),
            (f'{home}/.aws', '/home/devuser/.aws'),
            (f'{home}/.kube', '/home/devuser/.kube'),
        ]
        
        for local_path, mount_spec in optional_mounts:
            if Path(local_path).exists():
                mounts.append(f'{local_path}:{mount_spec}')
        
        # Named volumes for persistence
        mounts.extend([
            'devops-config:/home/devuser/.config',
            'terraform-cache:/home/devuser/.terraform.d',
        ])
        
        return mounts
    
    def _get_default_env_vars(self) -> Dict[str, str]:
        """Get default environment variables"""
        return {
            'TZ': 'UTC',
            'SHELL': '/bin/zsh',
            'UV_SYSTEM_PYTHON': '1',
            'UV_VENV_DIR': '/home/devuser/.venvs',
        }
    
    def _run_command(self, cmd: List[str], detach: bool = False, interactive: bool = False) -> bool:
        """Run a command"""
        try:
            if interactive:
                subprocess.run(cmd, check=True)
            else:
                result = subprocess.run(cmd, capture_output=not detach, check=True)
                if not detach and result.stdout:
                    print(result.stdout.decode())
            return True
        except subprocess.CalledProcessError as e:
            print(f"Command failed: {' '.join(cmd)}")
            if e.stderr:
                print(f"Error: {e.stderr.decode()}")
            return False


class DockerBackend(ContainerBackend):
    """Standard Docker backend"""
    
    def build(self) -> bool:
        """Build the container image"""
        return self._run_command(['docker', 'build', '-t', self.config.image, '.'])
    
    def run(self) -> bool:
        """Run the container"""
        cmd = self._build_run_command()
        return self._run_command(cmd, detach=True)
    
    def shell(self) -> bool:
        """Shell into container"""
        return self._run_command([
            'docker', 'exec', '-it', self.config.name, '/bin/zsh'
        ], interactive=True)
    
    def stop(self) -> bool:
        """Stop the container"""
        return self._run_command(['docker', 'stop', self.config.name])
    
    def status(self) -> str:
        """Get container status"""
        try:
            result = subprocess.run([
                'docker', 'inspect', '--format={{.State.Status}}', self.config.name
            ], capture_output=True, text=True, check=True)
            return result.stdout.strip()
        except subprocess.CalledProcessError:
            return 'not found'
    
    def remove(self) -> bool:
        """Remove the container"""
        return self._run_command(['docker', 'rm', '-f', self.config.name])
    
    def _build_run_command(self) -> List[str]:
        """Build the docker run command"""
        cmd = [
            'docker', 'run', '-d',
            '--name', self.config.name,
            '--hostname', self.config.name,
        ]
        
        # Add mounts
        mounts = self._get_default_mounts()
        for mount in mounts:
            cmd.extend(['-v', mount])
        
        # Add environment variables
        env_vars = self._get_default_env_vars()
        for key, value in env_vars.items():
            cmd.extend(['-e', f'{key}={value}'])
        
        # Add Docker socket for Docker-in-Docker
        cmd.extend(['-v', '/var/run/docker.sock:/var/run/docker.sock'])
        
        # Add the image
        cmd.append(self.config.image)
        
        # Keep container running
        cmd.extend(['tail', '-f', '/dev/null'])
        
        return cmd
    
    def _get_default_mounts(self) -> List[str]:
        """Get default volume mounts"""
        home = Path.home()
        workspace = self.config.workspace or str(Path.cwd())
        
        mounts = [
            f'{workspace}:/home/devuser/workspace',
            f'{home}/.ssh:/home/devuser/.ssh:ro',
        ]
        
        # Optional mounts (only if they exist)
        optional_mounts = [
            (f'{home}/.gitconfig', '/home/devuser/.gitconfig:ro'),
            (f'{home}/.aws', '/home/devuser/.aws'),
            (f'{home}/.kube', '/home/devuser/.kube'),
        ]
        
        for local_path, mount_spec in optional_mounts:
            if Path(local_path).exists():
                mounts.append(f'{local_path}:{mount_spec}')
        
        # Named volumes for persistence
        mounts.extend([
            'devops-config:/home/devuser/.config',
            'terraform-cache:/home/devuser/.terraform.d',
        ])
        
        return mounts
    
    def _get_default_env_vars(self) -> Dict[str, str]:
        """Get default environment variables"""
        return {
            'TZ': 'UTC',
            'SHELL': '/bin/zsh',
            'UV_SYSTEM_PYTHON': '1',
            'UV_VENV_DIR': '/home/devuser/.venvs',
        }
    
    def _run_command(self, cmd: List[str], detach: bool = False, interactive: bool = False) -> bool:
        """Run a command"""
        try:
            if interactive:
                subprocess.run(cmd, check=True)
            else:
                result = subprocess.run(cmd, capture_output=not detach, check=True)
                if not detach and result.stdout:
                    print(result.stdout.decode())
            return True
        except subprocess.CalledProcessError as e:
            print(f"Command failed: {' '.join(cmd)}")
            if e.stderr:
                print(f"Error: {e.stderr.decode()}")
            return False


class DevOpsContainer:
    """Main DevOps container management class"""
    
    def __init__(self, config: ContainerConfig = None):
        self.config = config or ContainerConfig()
        self.platform = Platform.detect()
        self.backend = self._get_backend()
    
    def _get_backend(self) -> ContainerBackend:
        """Get the appropriate backend for the platform"""
        if self.platform == 'orbstack':
            return OrbstackBackend(self.config)
        elif self.platform == 'docker':
            return DockerBackend(self.config)
        else:
            raise RuntimeError(f"Unsupported platform: {self.platform}")
    
    def build(self) -> bool:
        """Build the DevOps container"""
        print(f"🔨 Building DevOps container using {self.platform}...")
        success = self.backend.build()
        if success:
            print("✅ Container built successfully!")
        else:
            print("❌ Container build failed!")
        return success
    
    def create(self) -> bool:
        """Create and start the DevOps container"""
        print(f"🚀 Creating DevOps container using {self.platform}...")
        
        # Stop and remove existing container if it exists
        if self.backend.status() != 'not found':
            print("Stopping existing container...")
            self.backend.stop()
            self.backend.remove()
        
        # Build if image doesn't exist
        if not self._image_exists():
            print("Image not found, building...")
            if not self.build():
                return False
        
        # Run the container
        success = self.backend.run()
        if success:
            print(f"✅ DevOps container '{self.config.name}' created successfully!")
            print(f"💡 Access with: python3 devops-container.py shell")
            print(f"💡 Or with VS Code: code . (in this directory)")
        else:
            print("❌ Failed to create container!")
        return success
    
    def shell(self) -> bool:
        """Open shell in the DevOps container"""
        status = self.backend.status()
        if status == 'not found':
            print("❌ Container not found. Create it first with: python3 devops-container.py create")
            return False
        elif status == 'exited':
            print("📦 Container is stopped. Starting...")
            if not self._start_container():
                return False
        
        print(f"🐚 Opening shell in DevOps container...")
        return self.backend.shell()
    
    def stop(self) -> bool:
        """Stop the DevOps container"""
        print("🛑 Stopping DevOps container...")
        success = self.backend.stop()
        if success:
            print("✅ Container stopped successfully!")
        else:
            print("❌ Failed to stop container!")
        return success
    
    def status(self) -> str:
        """Get container status"""
        return self.backend.status()
    
    def remove(self) -> bool:
        """Remove the DevOps container"""
        print("🗑️  Removing DevOps container...")
        success = self.backend.remove()
        if success:
            print("✅ Container removed successfully!")
        else:
            print("❌ Failed to remove container!")
        return success
    
    def info(self) -> None:
        """Show container information"""
        print("📋 DevOps Container Information")
        print("=" * 40)
        print(f"Platform: {self.platform}")
        print(f"Container name: {self.config.name}")
        print(f"Image: {self.config.image}")
        print(f"Status: {self.status()}")
        print(f"Workspace: {self.config.workspace or 'current directory'}")
    
    def _image_exists(self) -> bool:
        """Check if the container image exists"""
        try:
            subprocess.run([
                'docker', 'inspect', self.config.image
            ], capture_output=True, check=True)
            return True
        except subprocess.CalledProcessError:
            return False
    
    def _start_container(self) -> bool:
        """Start a stopped container"""
        try:
            subprocess.run(['docker', 'start', self.config.name], check=True)
            return True
        except subprocess.CalledProcessError:
            return False


def main():
    parser = argparse.ArgumentParser(description="DevOps Container Management")
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Create command
    create_parser = subparsers.add_parser('create', help='Create and start the DevOps container')
    create_parser.add_argument('--name', default='devops-dev', help='Container name')
    create_parser.add_argument('--workspace', help='Workspace directory to mount')
    
    # Build command
    build_parser = subparsers.add_parser('build', help='Build the DevOps container image')
    
    # Shell command
    shell_parser = subparsers.add_parser('shell', help='Open shell in the DevOps container')
    
    # Stop command
    stop_parser = subparsers.add_parser('stop', help='Stop the DevOps container')
    
    # Status command
    status_parser = subparsers.add_parser('status', help='Show container status')
    
    # Remove command
    remove_parser = subparsers.add_parser('remove', help='Remove the DevOps container')
    
    # Info command
    info_parser = subparsers.add_parser('info', help='Show container information')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # Configure container
    config = ContainerConfig(
        name=getattr(args, 'name', 'devops-dev'),
        workspace=getattr(args, 'workspace', '')
    )
    
    try:
        container = DevOpsContainer(config)
        
        if args.command == 'create':
            success = container.create()
            sys.exit(0 if success else 1)
        elif args.command == 'build':
            success = container.build()
            sys.exit(0 if success else 1)
        elif args.command == 'shell':
            success = container.shell()
            sys.exit(0 if success else 1)
        elif args.command == 'stop':
            success = container.stop()
            sys.exit(0 if success else 1)
        elif args.command == 'status':
            status = container.status()
            print(f"Container status: {status}")
        elif args.command == 'remove':
            success = container.remove()
            sys.exit(0 if success else 1)
        elif args.command == 'info':
            container.info()
    
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()