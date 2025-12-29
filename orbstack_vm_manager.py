#!/usr/bin/env python3
"""
Orbstack VM Manager - Automated VM provisioning with development tools
"""

import os
import sys
import json
import time
import asyncio
import logging
import subprocess
import argparse
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

# Check for required dependencies before importing
def check_dependencies():
    missing = []
    dependencies = {
        'yaml': 'pyyaml',
        'jinja2': 'jinja2',
        'rich': 'rich'
    }
    
    for module, package in dependencies.items():
        try:
            __import__(module)
        except ImportError:
            missing.append(package)
    
    if missing:
        print(f"\n❌ Missing required Python packages: {', '.join(missing)}")
        print("\nTo install, run one of these commands:")
        print(f"  pip install {' '.join(missing)}")
        print("  pip install -r requirements.txt")
        print("\nIf you're using a virtual environment, make sure it's activated.")
        sys.exit(1)

# Check dependencies before proceeding
check_dependencies()

# Now import the modules
import yaml
from vm_state_cache import CachedVMStateManager, VMStatus

# Add parent directory to path to import the setup script
sys.path.append(str(Path(__file__).parent.parent))

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)


@dataclass
class VMConfig:
    """Configuration for a virtual machine"""
    name: str
    profile: str = "default"
    cpus: int = 2
    memory: str = "4G"
    disk: str = "20G"
    image: str = "ubuntu:24.04"
    tools: List[str] = field(default_factory=list)
    ssh_keys: List[str] = field(default_factory=list)
    github_username: Optional[str] = None
    user: Optional[str] = None  # Will be set from github_username if not specified
    hostname: Optional[str] = None
    cloud_init_file: Optional[str] = None
    env_vars: Dict[str, str] = field(default_factory=dict)
    ttyd: Optional[Dict[str, Any]] = None  # ttyd web terminal configuration
    
    def __post_init__(self):
        # If user is not set, use github_username or fallback to 'ubuntu'
        if not self.user:
            if self.github_username:
                # Sanitize GitHub username for use as Unix username
                self.user = self._sanitize_username(self.github_username)
            else:
                self.user = 'ubuntu'  # Standard Ubuntu cloud image default
        else:
            # Validate provided username
            self.user = self._validate_username(self.user)
        
        # Validate VM name
        self.name = self._validate_vm_name(self.name)
    
    def _sanitize_username(self, username: str) -> str:
        """Sanitize username for Unix compatibility"""
        import re
        # Convert to lowercase, remove invalid chars, limit length
        sanitized = re.sub(r'[^a-z0-9_-]', '', username.lower())[:32]
        # Ensure it starts with a letter or underscore
        if sanitized and not re.match(r'^[a-z_]', sanitized):
            sanitized = 'user_' + sanitized
        return sanitized or 'ubuntu'
    
    def _validate_username(self, username: str) -> str:
        """Validate username follows Linux username conventions"""
        import re
        if not re.match(r'^[a-z_][a-z0-9_-]{0,31}$', username):
            raise ValueError(f"Invalid username format: {username}")
        return username
    
    def _validate_vm_name(self, name: str) -> str:
        """Validate VM name follows naming conventions"""
        import re
        if not re.match(r'^[a-z][a-z0-9-]{0,62}$', name):
            raise ValueError(f"Invalid VM name format: {name}")
        return name


class OrbstackVMManager:
    """Main class for managing Orbstack VMs"""

    def __init__(self, config_dir: Path = None):
        self.config_dir = config_dir or Path(__file__).parent
        self.profiles_file = self.config_dir / "vm_profiles.yaml"
        self.state_file = self.config_dir / ".vm_state.json"
        # Use cached state manager for better performance
        self.state_manager = CachedVMStateManager(self.state_file)


    def _run_command(self, cmd: List[str], check: bool = True) -> subprocess.CompletedProcess:
        """Run a command and return the result"""
        logger.debug(f"Running command: {' '.join(cmd)}")
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=check)
            return result
        except subprocess.CalledProcessError as e:
            logger.error(f"Command failed: {e.cmd}")
            logger.error(f"stderr: {e.stderr}")
            raise

    def _run_orb_command(self, machine: str, cmd: str) -> str:
        """Run a command inside an Orbstack VM"""
        result = self._run_command(['orb', '-m', machine, 'bash', '-c', cmd])
        return result.stdout.strip()

    def load_profile(self, profile_name: str) -> Dict[str, Any]:
        """Load a VM profile from the profiles file"""
        if not self.profiles_file.exists():
            logger.warning(f"Profiles file not found: {self.profiles_file}")
            return {}

        with open(self.profiles_file, 'r') as f:
            profiles = yaml.safe_load(f)

        if profile_name not in profiles.get('profiles', {}):
            raise ValueError(f"Profile '{profile_name}' not found")

        return profiles['profiles'][profile_name]

    def create_vm(self, config: VMConfig) -> VMStatus:
        """Create a new Orbstack VM"""
        logger.info(f"Creating VM '{config.name}' with profile '{config.profile}'")

        # Update state using cached manager
        status = VMStatus(
            name=config.name,
            state="creating",
            created_at=datetime.now(),
            profile=config.profile
        )
        self.state_manager.update_state(config.name, status)

        try:
            # Load profile if specified
            if config.profile != "default":
                profile_data = self.load_profile(config.profile)
                # Override config with profile data
                config.cpus = profile_data.get('cpus', config.cpus)
                config.memory = profile_data.get('memory', config.memory)
                config.disk = profile_data.get('disk', config.disk)
                config.image = profile_data.get('image', config.image)
                config.tools = profile_data.get('tools', config.tools)
                # Get ttyd configuration from profile
                config.ttyd = profile_data.get('ttyd')
                # Get GitHub username from profile if not already set
                if not config.github_username:
                    config.github_username = profile_data.get('github_username')

            # Add GitHub SSH keys if username is provided
            if config.github_username and not config.ssh_keys:
                config.ssh_keys = [f'github:{config.github_username}']

            # Generate cloud-init configuration
            from cloud_init_generator import CloudInitGenerator
            generator = CloudInitGenerator(self.config_dir)
            cloud_init_path = generator.generate(config)

            # Create the VM
            create_cmd = [
                'orb', 'create', config.image, config.name
            ]

            # Add cloud-init if generated
            if cloud_init_path:
                create_cmd.extend(['--user-data', str(cloud_init_path)])

            logger.info(f"Creating VM with command: {' '.join(create_cmd)}")
            logger.info(f"Note: Orbstack will use default resources. Requested: {config.cpus} CPUs, {config.memory} memory")
            self._run_command(create_cmd)

            # Wait for VM to be ready
            logger.info("Waiting for VM to be ready...")
            time.sleep(5)  # Give it a moment to start

            # Get IP address
            try:
                ip_result = self._run_command(['orb', 'list', '--format', 'json'], check=False)
                if ip_result.returncode == 0:
                    machines = json.loads(ip_result.stdout)
                    for machine in machines:
                        if machine.get('name') == config.name:
                            status.ip_address = machine.get('ip_address')
                            break
            except Exception as e:
                logger.warning(f"Failed to get IP address: {e}")

            # Update status
            status.state = "running"
            self.state_manager.update_state(config.name, status)
            self.state_manager.sync()  # Ensure state is persisted

            logger.info(f"VM '{config.name}' created successfully")
            if status.ip_address:
                logger.info(f"IP address: {status.ip_address}")

            # Display web terminal URL if ttyd is configured
            if 'ttyd' in config.tools:
                ttyd_port = 7681
                if config.ttyd:
                    ttyd_port = config.ttyd.get('port', 7681)
                if status.ip_address:
                    logger.info(f"Web Terminal: http://{status.ip_address}:{ttyd_port}")
                else:
                    # Use OrbStack hostname pattern
                    logger.info(f"Web Terminal: http://{config.name}.orb.local:{ttyd_port}")

            # Monitor installation progress if tools are being installed
            if config.tools:
                logger.info("Monitoring tool installation progress...")
                self._monitor_installation(config.name)

            return status

        except Exception as e:
            logger.error(f"Failed to create VM '{config.name}': {e}")
            status.state = "error"
            status.error = str(e)
            self.state_manager.update_state(config.name, status)
            self.state_manager.sync()
            raise

    def _monitor_installation(self, vm_name: str, timeout: int = 600):
        """Monitor the installation progress in a VM"""
        start_time = time.time()

        while time.time() - start_time < timeout:
            try:
                # Check if setup script is still running
                result = self._run_orb_command(vm_name, "pgrep -f 'arm_dev_tools_setup.py' || echo 'done'")

                if result == 'done':
                    # Check if installation was successful
                    log_check = self._run_orb_command(vm_name, "tail -n 20 /var/log/cloud-init-output.log 2>/dev/null || echo 'no log'")
                    if "Setup complete!" in log_check:
                        logger.info(f"Installation completed successfully on VM '{vm_name}'")
                        break
                    elif "error" in log_check.lower() or "failed" in log_check.lower():
                        logger.error(f"Installation failed on VM '{vm_name}'")
                        logger.error(log_check)
                        break
                else:
                    logger.info(f"Installation still in progress on VM '{vm_name}'...")

                time.sleep(10)

            except Exception as e:
                logger.warning(f"Failed to check installation status: {e}")
                time.sleep(10)

    def list_vms(self) -> List[VMStatus]:
        """List all VMs and their status"""
        # Get actual VM list from Orbstack
        try:
            result = self._run_command(['orb', 'list', '--format', 'json'], check=False)
            if result.returncode == 0:
                machines = json.loads(result.stdout)

                # Update our state with actual data
                current_vms = {m['name'] for m in machines}
                cached_states = self.state_manager.get_all_states()

                for machine in machines:
                    name = machine['name']
                    existing_state = self.state_manager.get_state(name)
                    if existing_state:
                        existing_state.state = machine.get('state', 'unknown')
                        existing_state.ip_address = machine.get('ip_address')
                        self.state_manager.update_state(name, existing_state)
                    else:
                        # VM exists but not in our state
                        new_status = VMStatus(
                            name=name,
                            state=machine.get('state', 'unknown'),
                            ip_address=machine.get('ip_address')
                        )
                        self.state_manager.update_state(name, new_status)

                # Mark VMs that no longer exist
                for name in cached_states:
                    if name not in current_vms:
                        deleted_state = cached_states[name]
                        deleted_state.state = 'deleted'
                        self.state_manager.update_state(name, deleted_state)

                self.state_manager.sync()

        except Exception as e:
            logger.error(f"Failed to list VMs from Orbstack: {e}")

        return list(self.state_manager.get_all_states().values())

    def destroy_vm(self, name: str, force: bool = False):
        """Destroy a VM"""
        logger.info(f"Destroying VM '{name}'")

        try:
            # Stop the VM first
            self._run_command(['orb', 'stop', name], check=False)
            time.sleep(2)

            # Delete the VM
            delete_cmd = ['orb', 'delete', name]
            if force:
                delete_cmd.append('--force')

            self._run_command(delete_cmd)

            # Update state
            existing_state = self.state_manager.get_state(name)
            if existing_state:
                existing_state.state = 'deleted'
                self.state_manager.update_state(name, existing_state)
                self.state_manager.sync()

            logger.info(f"VM '{name}' destroyed successfully")

        except Exception as e:
            logger.error(f"Failed to destroy VM '{name}': {e}")
            raise

    def start_vm(self, name: str):
        """Start a stopped VM"""
        logger.info(f"Starting VM '{name}'")
        self._run_command(['orb', 'start', name])
        existing_state = self.state_manager.get_state(name)
        if existing_state:
            existing_state.state = 'running'
            self.state_manager.update_state(name, existing_state)
            self.state_manager.sync()

    def stop_vm(self, name: str):
        """Stop a running VM"""
        logger.info(f"Stopping VM '{name}'")
        self._run_command(['orb', 'stop', name])
        existing_state = self.state_manager.get_state(name)
        if existing_state:
            existing_state.state = 'stopped'
            self.state_manager.update_state(name, existing_state)
            self.state_manager.sync()

    def ssh_to_vm(self, name: str, command: Optional[str] = None):
        """SSH into a VM or run a command"""
        if command:
            return self._run_orb_command(name, command)
        else:
            # Interactive SSH
            subprocess.run(['orb', 'shell', name])

    async def create_batch_vms(self, configs: List[VMConfig], parallel: bool = True):
        """Create multiple VMs, optionally in parallel"""
        if parallel:
            # Create VMs in parallel using asyncio
            tasks = []
            for config in configs:
                task = asyncio.create_task(self._create_vm_async(config))
                tasks.append(task)

            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Process results
            created = []
            failed = []
            for config, result in zip(configs, results):
                if isinstance(result, Exception):
                    failed.append((config.name, str(result)))
                else:
                    created.append(result)

            return created, failed
        else:
            # Create VMs sequentially
            created = []
            failed = []
            for config in configs:
                try:
                    status = self.create_vm(config)
                    created.append(status)
                except Exception as e:
                    failed.append((config.name, str(e)))

            return created, failed

    async def _create_vm_async(self, config: VMConfig) -> VMStatus:
        """Async wrapper for create_vm"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.create_vm, config)


def main():
    parser = argparse.ArgumentParser(description="Orbstack VM Manager")
    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Create command
    create_parser = subparsers.add_parser('create', help='Create a new VM')
    create_parser.add_argument('--name', required=True, help='VM name')
    create_parser.add_argument('--profile', default='default', help='VM profile')
    create_parser.add_argument('--cpus', type=int, default=2, help='Number of CPUs')
    create_parser.add_argument('--memory', default='4G', help='Memory size')
    create_parser.add_argument('--disk', default='20G', help='Disk size')
    create_parser.add_argument('--image', default='ubuntu:24.04', help='Base image')
    create_parser.add_argument('--tools', nargs='+', help='Tools to install')
    create_parser.add_argument('--github-username', default=os.environ.get('DEFAULT_GITHUB_USERNAME', ''), 
                              help='GitHub username for SSH keys (default: from env or config)')
    create_parser.add_argument('--ssh-keys', nargs='+', help='SSH key paths or content')

    # Create batch command
    batch_parser = subparsers.add_parser('create-batch', help='Create multiple VMs')
    batch_parser.add_argument('--config', required=True, help='Batch configuration file')
    batch_parser.add_argument('--parallel', action='store_true', help='Create VMs in parallel')

    # List command
    list_parser = subparsers.add_parser('list', help='List all VMs')
    list_parser.add_argument('--format', choices=['table', 'json'], default='table', help='Output format')

    # Destroy command
    destroy_parser = subparsers.add_parser('destroy', help='Destroy a VM')
    destroy_parser.add_argument('--name', required=True, help='VM name')
    destroy_parser.add_argument('--force', action='store_true', help='Force destroy')

    # Start/Stop commands
    start_parser = subparsers.add_parser('start', help='Start a VM')
    start_parser.add_argument('--name', required=True, help='VM name')

    stop_parser = subparsers.add_parser('stop', help='Stop a VM')
    stop_parser.add_argument('--name', required=True, help='VM name')

    # SSH command
    ssh_parser = subparsers.add_parser('ssh', help='SSH into a VM')
    ssh_parser.add_argument('--name', required=True, help='VM name')
    ssh_parser.add_argument('--command', help='Command to run')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    manager = OrbstackVMManager()

    try:
        if args.command == 'create':
            config = VMConfig(
                name=args.name,
                profile=args.profile,
                cpus=args.cpus,
                memory=args.memory,
                disk=args.disk,
                image=args.image,
                tools=args.tools or [],
                github_username=args.github_username,
                ssh_keys=args.ssh_keys or []
            )
            status = manager.create_vm(config)
            print(f"✓ VM '{status.name}' created successfully")
            if status.ip_address:
                print(f"  IP: {status.ip_address}")

            # Show web terminal URL if ttyd is in the tools
            if args.tools and 'ttyd' in args.tools:
                ttyd_port = 7681
                if status.ip_address:
                    print(f"  Web Terminal: http://{status.ip_address}:{ttyd_port}")
                else:
                    print(f"  Web Terminal: http://{config.name}.orb.local:{ttyd_port}")

        elif args.command == 'create-batch':
            # Load batch configuration
            with open(args.config, 'r') as f:
                batch_config = yaml.safe_load(f)

            configs = []
            for vm_data in batch_config['vms']:
                config = VMConfig(**vm_data)
                configs.append(config)

            # Run async batch creation
            created, failed = asyncio.run(manager.create_batch_vms(configs, parallel=args.parallel))

            print(f"\n✓ Created {len(created)} VMs successfully")
            for status in created:
                print(f"  - {status.name} ({status.ip_address or 'no IP yet'})")

            if failed:
                print(f"\n✗ Failed to create {len(failed)} VMs")
                for name, error in failed:
                    print(f"  - {name}: {error}")

        elif args.command == 'list':
            vms = manager.list_vms()

            if args.format == 'json':
                data = []
                for vm in vms:
                    data.append({
                        'name': vm.name,
                        'state': vm.state,
                        'ip_address': vm.ip_address,
                        'profile': vm.profile,
                        'created_at': vm.created_at.isoformat() if vm.created_at else None
                    })
                print(json.dumps(data, indent=2))
            else:
                # Table format
                print(f"{'Name':<20} {'State':<10} {'IP Address':<15} {'Profile':<15} {'Created':<20}")
                print("-" * 80)
                for vm in vms:
                    created = vm.created_at.strftime('%Y-%m-%d %H:%M') if vm.created_at else 'Unknown'
                    print(f"{vm.name:<20} {vm.state:<10} {vm.ip_address or 'N/A':<15} {vm.profile or 'N/A':<15} {created:<20}")

        elif args.command == 'destroy':
            manager.destroy_vm(args.name, force=args.force)
            print(f"✓ VM '{args.name}' destroyed")

        elif args.command == 'start':
            manager.start_vm(args.name)
            print(f"✓ VM '{args.name}' started")

        elif args.command == 'stop':
            manager.stop_vm(args.name)
            print(f"✓ VM '{args.name}' stopped")

        elif args.command == 'ssh':
            if args.command:
                result = manager.ssh_to_vm(args.name, args.command)
                print(result)
            else:
                manager.ssh_to_vm(args.name)

    except Exception as e:
        logger.error(f"Command failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

