#!/usr/bin/env python3
"""
Cloud-Init Configuration Generator for Orbstack VMs
"""

import os
import yaml
import base64
import tempfile
import shlex
import re
from pathlib import Path
from typing import Dict, List, Optional, Any
from jinja2 import Template, Environment, FileSystemLoader


class CloudInitGenerator:
    """Generate cloud-init configurations for VM provisioning"""

    def __init__(self, config_dir: Path = None):
        self.config_dir = config_dir or Path(__file__).parent
        self.templates_dir = self.config_dir / "templates"
        self.output_dir = self.config_dir / ".cloud-init"
        self.output_dir.mkdir(exist_ok=True)

        # Allowed directories for SSH key paths (security measure)
        self.allowed_ssh_dirs = [
            Path.home() / '.ssh',
            Path('/etc/ssh'),
            self.config_dir / 'keys',
        ]

        # Setup Jinja2 environment
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(self.templates_dir)),
            trim_blocks=True,
            lstrip_blocks=True
        )

    def generate(self, vm_config) -> Path:
        """Generate cloud-init configuration for a VM"""
        # Prepare the setup script
        setup_script = self._generate_setup_script(vm_config)

        # Load the arm_dev_tools_setup.py script from local file
        arm_tools_script_path = self.config_dir / "configs" / "arm_dev_tools_setup.py"
        if arm_tools_script_path.exists():
            with open(arm_tools_script_path, 'r') as f:
                arm_tools_content = f.read()
        else:
            arm_tools_content = "#!/usr/bin/env python3\nprint('Error: arm_dev_tools_setup.py not found')\nexit(1)"

        # Get SSH keys
        ssh_keys = self._get_ssh_keys(vm_config.ssh_keys)

        # Check for ttyd configuration
        ttyd_config = getattr(vm_config, 'ttyd', None)
        ttyd_enabled = 'ttyd' in getattr(vm_config, 'tools', [])
        
        # Calculate resource limits
        cpu_limit = None
        memory_limit = None
        
        # Convert CPU count to percentage (100% per CPU)
        if hasattr(vm_config, 'cpus') and vm_config.cpus:
            cpu_limit = vm_config.cpus * 100
            
        # Keep memory as-is (e.g., "4G", "8G")
        if hasattr(vm_config, 'memory') and vm_config.memory:
            memory_limit = vm_config.memory

        # Build cloud-init data
        cloud_init_data = {
            'users': [
                {
                    'name': vm_config.user,
                    'groups': ['sudo', 'docker'],
                    'sudo': 'ALL=(ALL) NOPASSWD:ALL',
                    'shell': '/bin/bash',
                    'ssh_authorized_keys': ssh_keys
                }
            ],
            'hostname': vm_config.hostname or vm_config.name,
            'package_update': True,
            'package_upgrade': True,
            'packages': [
                'curl',
                'wget',
                'git',
                'build-essential',
                'python3',
                'python3-pip',
                'python3-venv',
                'python3-dev'
            ],
            'write_files': self._build_write_files(vm_config, setup_script, arm_tools_content, ttyd_enabled, ttyd_config),
            'runcmd': [
                # Create necessary directories
                'mkdir -p /home/{}/projects /home/{}/.venvs /home/{}/.local/bin'.format(vm_config.user, vm_config.user, vm_config.user),
                'chown -R {}:{} /home/{}/projects /home/{}/.venvs /home/{}/.local/bin'.format(vm_config.user, vm_config.user, vm_config.user, vm_config.user, vm_config.user),
                # Set environment variables (safely quoted)
                *[f'echo "export {shlex.quote(k)}={shlex.quote(v)}" >> /etc/environment' for k, v in vm_config.env_vars.items()],
                # Add Python environment variables
                'echo "export UV_SYSTEM_PYTHON=1" >> /etc/environment',
                'echo "export UV_VENV_DIR=/home/{}/.venvs" >> /etc/environment'.format(vm_config.user),
                'echo "export PATH=/home/{}/.local/bin:$PATH" >> /etc/environment'.format(vm_config.user),
                # Install uv
                'su - {} -c "curl -LsSf https://astral.sh/uv/install.sh | sh"'.format(vm_config.user),
                # Create default virtual environment
                'su - {} -c "source /home/{}/.local/bin/env && uv venv /home/{}/.venvs/default"'.format(vm_config.user, vm_config.user, vm_config.user),
                # Install common Python packages
                'su - {} -c "source /home/{}/.local/bin/env && /home/{}/.venvs/default/bin/uv pip install requests rich click pyyaml jinja2"'.format(vm_config.user, vm_config.user, vm_config.user),
                # The arm_dev_tools_setup.py is already written to /tmp/ by cloud-init
                # Run the setup script with selected tools (safely quoted)
                f'su - {shlex.quote(vm_config.user)} -c "cd /home/{shlex.quote(vm_config.user)} && python3 /home/{shlex.quote(vm_config.user)}/setup_dev_tools.py"',
                # Clean up
                'rm -f /tmp/arm_dev_tools_setup.py',
                # If minikube was installed, start it with the configured resources
                'if command -v minikube >/dev/null 2>&1 && [ -f /home/{}/.vm_resources.conf ]; then '.format(vm_config.user) +
                'source /home/{}/.vm_resources.conf && '.format(vm_config.user) +
                'su - {} -c "minikube start --driver=docker --cpus=${{VM_CPUS:-2}} --memory=${{VM_MEMORY:-2048}}" || true; '.format(vm_config.user) +
                'fi',
                # Signal completion
                'echo "Cloud-init setup completed" > /var/log/cloud-init-complete'
            ] + self._build_ttyd_runcmd(vm_config, ttyd_enabled, ttyd_config)
        }

        # Add custom runcmd if provided
        if hasattr(vm_config, 'custom_commands'):
            cloud_init_data['runcmd'].extend(vm_config.custom_commands)

        # Write cloud-init file
        output_file = self.output_dir / f"{vm_config.name}-cloud-init.yaml"
        with open(output_file, 'w') as f:
            yaml.dump(cloud_init_data, f, default_flow_style=False)

        return output_file

    def _build_write_files(self, vm_config, setup_script: str, arm_tools_content: str,
                            ttyd_enabled: bool, ttyd_config: dict) -> list:
        """Build the write_files section for cloud-init"""
        files = [
            {
                'path': '/home/{}/setup_dev_tools.py'.format(vm_config.user),
                'permissions': '0755',
                'owner': '{}:{}'.format(vm_config.user, vm_config.user),
                'content': setup_script
            },
            {
                'path': '/home/{}/tools_to_install.txt'.format(vm_config.user),
                'permissions': '0644',
                'owner': '{}:{}'.format(vm_config.user, vm_config.user),
                'content': '\n'.join(vm_config.tools)
            },
            {
                'path': '/tmp/arm_dev_tools_setup.py',
                'permissions': '0755',
                'owner': 'root:root',
                'content': arm_tools_content
            },
            {
                'path': '/home/{}/.vm_resources.conf'.format(vm_config.user),
                'permissions': '0644',
                'owner': '{}:{}'.format(vm_config.user, vm_config.user),
                'content': '# VM Resource Configuration\nVM_CPUS={}\nVM_MEMORY={}\n'.format(
                    vm_config.cpus,
                    vm_config.memory.rstrip('G') + '000' if vm_config.memory.endswith('G') else vm_config.memory
                )
            }
        ]

        # Add ttyd systemd service if enabled
        if ttyd_enabled:
            port = 7681
            shell = '/bin/bash'
            if ttyd_config:
                port = ttyd_config.get('port', 7681)
                shell = ttyd_config.get('shell', '/bin/bash')

            ttyd_service = '''[Unit]
Description=ttyd - Web Terminal
After=network.target

[Service]
Type=simple
User={user}
ExecStart=/usr/local/bin/ttyd -p {port} -W {shell}
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
'''.format(user=vm_config.user, port=port, shell=shell)

            files.append({
                'path': '/etc/systemd/system/ttyd.service',
                'permissions': '0644',
                'owner': 'root:root',
                'content': ttyd_service
            })

            # Add a simple welcome message for ttyd
            welcome_script = '''#!/bin/bash
echo ""
echo "==============================================="
echo "  Web Terminal - {hostname}"
echo "==============================================="
echo ""
echo "User: {user}"
echo "Tools installed: {tools}"
echo ""
exec bash
'''.format(
                hostname=vm_config.hostname or vm_config.name,
                user=vm_config.user,
                tools=', '.join(vm_config.tools) if vm_config.tools else 'minimal'
            )

            files.append({
                'path': '/home/{}/ttyd-shell.sh'.format(vm_config.user),
                'permissions': '0755',
                'owner': '{}:{}'.format(vm_config.user, vm_config.user),
                'content': welcome_script
            })

        return files

    def _build_ttyd_runcmd(self, vm_config, ttyd_enabled: bool, ttyd_config: dict) -> list:
        """Build runcmd entries for ttyd setup"""
        if not ttyd_enabled:
            return []

        autostart = True
        if ttyd_config:
            autostart = ttyd_config.get('autostart', True)

        commands = []
        if autostart:
            commands.extend([
                # Enable and start ttyd service
                'systemctl daemon-reload',
                'systemctl enable ttyd.service',
                'systemctl start ttyd.service',
            ])

        return commands

    def _get_base_template(self) -> str:
        """Get the base cloud-init template"""
        # For now, we'll use the generated dict directly
        # In the future, this could load from a Jinja2 template
        return ""

    def _generate_setup_script(self, vm_config) -> str:
        """Generate the setup script that will run inside the VM"""
        script = '''#!/usr/bin/env python3
"""
Automated setup script for development tools
Generated by Orbstack VM Manager
"""

import os
import sys
import subprocess
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def main():
    # Read tools to install
    tools_file = '/home/{user}/tools_to_install.txt'
    if os.path.exists(tools_file):
        with open(tools_file, 'r') as f:
            tools = [t.strip() for t in f.readlines() if t.strip()]
    else:
        tools = {tools}

    if not tools:
        logger.info("No tools specified, installing all tools")
        cmd = ['python3', '/tmp/arm_dev_tools_setup.py', '--yes']
    else:
        logger.info(f"Installing tools: {{', '.join(tools)}}")
        cmd = ['python3', '/tmp/arm_dev_tools_setup.py', '--yes', '--only'] + tools

    # Run the installation
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        logger.info("Installation output:")
        print(result.stdout)
        if result.stderr:
            logger.error("Installation errors:")
            print(result.stderr)

        if result.returncode == 0:
            logger.info("Installation completed successfully")
        else:
            logger.error(f"Installation failed with code {{result.returncode}}")
            sys.exit(result.returncode)
    except Exception as e:
        logger.error(f"Failed to run installation: {{e}}")
        sys.exit(1)

if __name__ == "__main__":
    main()
'''.format(user=vm_config.user, tools=repr(vm_config.tools))

        return script

    def _get_ssh_keys(self, key_paths: List[str]) -> List[str]:
        """Get SSH public keys from paths, GitHub, or use default"""
        ssh_keys = []

        # Try to get default SSH key if none specified
        if not key_paths:
            default_key_path = Path.home() / '.ssh' / 'id_rsa.pub'
            if default_key_path.exists():
                key_paths = [str(default_key_path)]

        # Read SSH keys
        for key_path in key_paths:
            if key_path.startswith('github:'):
                # Extract GitHub username
                github_user = key_path.split(':', 1)[1]
                keys = self._fetch_github_keys(github_user)
                ssh_keys.extend(keys)
            else:
                key_file = Path(key_path).expanduser()
                if key_file.exists():
                    with open(key_file, 'r') as f:
                        ssh_keys.append(f.read().strip())
                else:
                    # Assume it's the key content itself
                    ssh_keys.append(key_path)

        return ssh_keys

    def _fetch_github_keys(self, username: str) -> List[str]:
        """Fetch public SSH keys from GitHub"""
        import urllib.request
        import urllib.error

        url = f"https://github.com/{username}.keys"
        try:
            with urllib.request.urlopen(url) as response:
                keys_content = response.read().decode('utf-8')
                # Split by newlines and filter out empty lines
                keys = [key.strip() for key in keys_content.splitlines() if key.strip()]
                if keys:
                    print(f"✓ Fetched {len(keys)} SSH keys from GitHub user '{username}'")
                else:
                    print(f"⚠️  No SSH keys found for GitHub user '{username}'")
                return keys
        except urllib.error.HTTPError as e:
            if e.code == 404:
                print(f"⚠️  GitHub user '{username}' not found")
            else:
                print(f"⚠️  Failed to fetch keys from GitHub: {e}")
        except Exception as e:
            print(f"⚠️  Error fetching GitHub keys: {e}")

        return []
    
    def _validate_ssh_key_path(self, key_path: str) -> Path:
        """Validate SSH key path is within allowed directories"""
        key_file = Path(key_path).expanduser().resolve()
        
        # Check if path is within allowed directories
        if not any(self._is_path_safe(key_file, allowed_dir) for allowed_dir in self.allowed_ssh_dirs):
            raise ValueError(f"SSH key path outside allowed directories: {key_path}")
        
        # Check file permissions (should not be world-readable for private keys)
        if key_file.exists():
            mode = key_file.stat().st_mode
            if mode & 0o044:  # World or group readable
                print(f"⚠️  Warning: SSH key file has permissive permissions: {key_path}")
        
        return key_file
    
    def _is_path_safe(self, path: Path, allowed_dir: Path) -> bool:
        """Check if path is safely within allowed directory"""
        try:
            allowed_dir = allowed_dir.expanduser().resolve()
            return path.is_relative_to(allowed_dir)
        except (ValueError, OSError):
            return False

    def generate_from_template(self, template_name: str, context: Dict[str, Any]) -> str:
        """Generate content from a Jinja2 template"""
        template = self.jinja_env.get_template(template_name)
        return template.render(**context)

    def create_batch_config(self, vm_configs: List[Any]) -> List[Path]:
        """Generate cloud-init configs for multiple VMs"""
        configs = []
        for vm_config in vm_configs:
            config_path = self.generate(vm_config)
            configs.append(config_path)
        return configs

