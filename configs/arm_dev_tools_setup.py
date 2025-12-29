#!/usr/bin/env python3
"""
ARM Development Tools Setup - Clean and modular installer
Installs Terraform, AWS CLI v2, Docker, Kubernetes tools, and Claude Code on ARM64 Ubuntu
"""

import os
import sys
import json
import logging
import subprocess
import platform
import argparse
from typing import Dict, List, Optional, Tuple
from abc import ABC, abstractmethod
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)


@dataclass
class ToolInfo:
    """Information about a tool to be installed"""
    name: str
    version: Optional[str] = None
    installed: bool = False
    skip: bool = False


class ToolInstaller(ABC):
    """Abstract base class for tool installers"""

    def __init__(self, config: Dict):
        self.config = config
        self.name = self.__class__.__name__.replace('Installer', '').lower()

    @abstractmethod
    def check_installed(self) -> Tuple[bool, Optional[str]]:
        """Check if tool is installed and return version"""
        pass

    @abstractmethod
    def install(self) -> bool:
        """Install the tool"""
        pass

    @abstractmethod
    def uninstall(self) -> bool:
        """Uninstall the tool"""
        pass

    def run_command(self, cmd: List[str], shell: bool = False, check: bool = True) -> subprocess.CompletedProcess:
        """Run a command with error handling"""
        try:
            if shell:
                cmd = ' '.join(cmd)
            return subprocess.run(cmd, shell=shell, check=check, capture_output=True, text=True)
        except subprocess.CalledProcessError as e:
            logger.error(f"Command failed: {e.cmd}")
            logger.error(f"stdout: {e.stdout}")
            logger.error(f"stderr: {e.stderr}")
            raise

    def confirm_action(self, message: str, default: bool = False) -> bool:
        """Ask user for confirmation"""
        if self.config.get('yes_to_all'):
            return True

        prompt = f"{message} [{'Y/n' if default else 'y/N'}]: "
        while True:
            response = input(prompt).lower().strip()
            if not response:
                return default
            if response in ['y', 'yes']:
                return True
            if response in ['n', 'no']:
                return False
            print("Please answer 'y' or 'n'")


class DockerInstaller(ToolInstaller):
    """Docker installation handler"""

    def check_installed(self) -> Tuple[bool, Optional[str]]:
        try:
            result = self.run_command(['docker', '--version'], check=False)
            if result.returncode == 0:
                version = result.stdout.strip()
                return True, version
        except Exception:
            pass
        return False, None

    def install(self) -> bool:
        logger.info("Installing Docker...")
        try:
            # Download and run Docker install script
            self.run_command(['curl', '-fsSL', 'https://get.docker.com', '-o', '/tmp/get-docker.sh'])
            self.run_command(['sudo', 'sh', '/tmp/get-docker.sh'])
            self.run_command(['sudo', 'usermod', '-aG', 'docker', os.environ['USER']])
            os.remove('/tmp/get-docker.sh')
            logger.info("Docker installed successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to install Docker: {e}")
            return False

    def uninstall(self) -> bool:
        logger.info("Uninstalling Docker...")
        try:
            self.run_command(['sudo', 'apt', 'remove', '-y', 'docker-ce', 'docker-ce-cli', 'containerd.io'])
            return True
        except Exception:
            return False


class MinikubeInstaller(ToolInstaller):
    """Minikube installation handler"""

    def check_installed(self) -> Tuple[bool, Optional[str]]:
        try:
            result = self.run_command(['minikube', 'version', '--short'], check=False)
            if result.returncode == 0:
                version = result.stdout.strip()
                return True, version
        except Exception:
            pass
        return False, None

    def install(self) -> bool:
        logger.info("Installing Minikube...")
        try:
            arch = platform.machine()
            if arch == 'aarch64':
                arch = 'arm64'

            url = f"https://storage.googleapis.com/minikube/releases/latest/minikube-linux-{arch}"
            self.run_command(['curl', '-LO', url])
            self.run_command(['sudo', 'install', f'minikube-linux-{arch}', '/usr/local/bin/minikube'])
            os.remove(f'minikube-linux-{arch}')
            logger.info("Minikube installed successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to install Minikube: {e}")
            return False

    def uninstall(self) -> bool:
        try:
            self.run_command(['sudo', 'rm', '-f', '/usr/local/bin/minikube'])
            return True
        except Exception:
            return False


class KubectlInstaller(ToolInstaller):
    """Kubectl installation handler"""

    def check_installed(self) -> Tuple[bool, Optional[str]]:
        try:
            result = self.run_command(['kubectl', 'version', '--client', '--short'], check=False)
            if result.returncode == 0:
                version = result.stdout.strip()
                return True, version
        except Exception:
            pass
        return False, None

    def install(self) -> bool:
        logger.info("Installing kubectl...")
        try:
            arch = platform.machine()
            if arch == 'aarch64':
                arch = 'arm64'

            # Get latest stable version
            result = self.run_command(['curl', '-L', '-s', 'https://dl.k8s.io/release/stable.txt'])
            version = result.stdout.strip()

            url = f"https://dl.k8s.io/release/{version}/bin/linux/{arch}/kubectl"
            self.run_command(['curl', '-LO', url])
            self.run_command(['sudo', 'install', 'kubectl', '/usr/local/bin/kubectl'])
            os.remove('kubectl')
            logger.info("kubectl installed successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to install kubectl: {e}")
            return False

    def uninstall(self) -> bool:
        try:
            self.run_command(['sudo', 'rm', '-f', '/usr/local/bin/kubectl'])
            return True
        except Exception:
            return False


class TerraformInstaller(ToolInstaller):
    """Terraform installation handler"""

    def check_installed(self) -> Tuple[bool, Optional[str]]:
        try:
            result = self.run_command(['terraform', 'version', '-json'], check=False)
            if result.returncode == 0:
                version_data = json.loads(result.stdout)
                version = version_data.get('terraform_version', 'unknown')
                return True, version
        except Exception:
            pass
        return False, None

    def install(self) -> bool:
        logger.info("Installing Terraform...")
        try:
            # Add HashiCorp GPG key (using secure subprocess piping)
            proc1 = subprocess.Popen(['wget', '-O-', 'https://apt.releases.hashicorp.com/gpg'], 
                                   stdout=subprocess.PIPE)
            proc2 = subprocess.Popen(['sudo', 'gpg', '--dearmor', '-o', 
                                    '/usr/share/keyrings/hashicorp-archive-keyring.gpg'],
                                   stdin=proc1.stdout, stderr=subprocess.PIPE)
            proc1.stdout.close()
            _, stderr = proc2.communicate()
            if proc2.returncode != 0:
                raise subprocess.CalledProcessError(proc2.returncode, 'gpg key installation', stderr)

            # Add repository (using secure subprocess piping)
            lsb_release = subprocess.check_output(['lsb_release', '-cs']).decode().strip()
            repo_line = f"deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com {lsb_release} main"
            proc = subprocess.Popen(['sudo', 'tee', '/etc/apt/sources.list.d/hashicorp.list'],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
            proc.communicate(input=repo_line)
            if proc.returncode != 0:
                raise subprocess.CalledProcessError(proc.returncode, 'repository addition')

            # Update and install
            self.run_command(['sudo', 'apt', 'update'])
            self.run_command(['sudo', 'apt', 'install', '-y', 'terraform'])
            logger.info("Terraform installed successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to install Terraform: {e}")
            return False

    def uninstall(self) -> bool:
        try:
            self.run_command(['sudo', 'apt', 'remove', '-y', 'terraform'])
            return True
        except Exception:
            return False


class AWSCLIInstaller(ToolInstaller):
    """AWS CLI v2 installation handler"""

    def check_installed(self) -> Tuple[bool, Optional[str]]:
        try:
            result = self.run_command(['aws', '--version'], check=False)
            if result.returncode == 0:
                version = result.stdout.strip()
                return True, version
        except Exception:
            pass
        return False, None

    def install(self) -> bool:
        logger.info("Installing AWS CLI v2...")
        try:
            arch = platform.machine()
            if arch == 'x86_64':
                url = "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip"
            else:
                url = "https://awscli.amazonaws.com/awscli-exe-linux-aarch64.zip"

            # Increase file descriptor limit for unzip
            import resource
            soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
            resource.setrlimit(resource.RLIMIT_NOFILE, (min(65536, hard), hard))

            self.run_command(['curl', url, '-o', 'awscliv2.zip'])
            self.run_command(['unzip', '-q', 'awscliv2.zip'])
            self.run_command(['sudo', './aws/install'])

            # Cleanup
            import shutil
            os.remove('awscliv2.zip')
            shutil.rmtree('aws')

            logger.info("AWS CLI installed successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to install AWS CLI: {e}")
            return False

    def uninstall(self) -> bool:
        try:
            self.run_command(['sudo', 'rm', '-rf', '/usr/local/aws-cli'])
            self.run_command(['sudo', 'rm', '-f', '/usr/local/bin/aws'])
            return True
        except Exception:
            return False


class TtydInstaller(ToolInstaller):
    """ttyd web terminal installation handler"""

    def check_installed(self) -> Tuple[bool, Optional[str]]:
        try:
            result = self.run_command(['ttyd', '--version'], check=False)
            if result.returncode == 0:
                version = result.stdout.strip()
                return True, version
        except Exception:
            pass
        return False, None

    def install(self) -> bool:
        logger.info("Installing ttyd (web terminal)...")
        try:
            arch = platform.machine()
            if arch == 'aarch64':
                arch = 'aarch64'
            elif arch == 'x86_64':
                arch = 'x86_64'
            else:
                logger.error(f"Unsupported architecture for ttyd: {arch}")
                return False

            # Get latest release from GitHub
            result = self.run_command([
                'curl', '-s', 'https://api.github.com/repos/tsl0922/ttyd/releases/latest'
            ])
            import json
            release_data = json.loads(result.stdout)

            # Find the right asset for our architecture
            download_url = None
            for asset in release_data.get('assets', []):
                asset_name = asset.get('name', '')
                if f'ttyd.{arch}' in asset_name:
                    download_url = asset.get('browser_download_url')
                    break

            if not download_url:
                # Fallback to direct download
                tag_name = release_data.get('tag_name', '1.7.7')
                download_url = f"https://github.com/tsl0922/ttyd/releases/download/{tag_name}/ttyd.{arch}"

            # Download and install
            self.run_command(['curl', '-L', download_url, '-o', '/tmp/ttyd'])
            self.run_command(['sudo', 'install', '-m', '755', '/tmp/ttyd', '/usr/local/bin/ttyd'])
            os.remove('/tmp/ttyd')

            logger.info("ttyd installed successfully")
            logger.info("Start with: ttyd -p 7681 bash")
            return True
        except Exception as e:
            logger.error(f"Failed to install ttyd: {e}")
            return False

    def uninstall(self) -> bool:
        try:
            self.run_command(['sudo', 'rm', '-f', '/usr/local/bin/ttyd'])
            return True
        except Exception:
            return False


class ClaudeCodeInstaller(ToolInstaller):
    """Claude Code installation handler"""

    def check_installed(self) -> Tuple[bool, Optional[str]]:
        try:
            result = self.run_command(['claude-code', '--version'], check=False)
            if result.returncode == 0:
                version = result.stdout.strip()
                return True, version
        except Exception:
            pass
        return False, None

    def _ensure_nodejs(self) -> bool:
        """Ensure Node.js 18+ is installed"""
        try:
            result = self.run_command(['node', '--version'], check=False)
            if result.returncode == 0:
                version_str = result.stdout.strip().lstrip('v')
                major_version = int(version_str.split('.')[0])
                if major_version >= 18:
                    return True
                logger.info("Node.js version too old, upgrading...")
            else:
                logger.info("Node.js not found, installing...")

            # Install Node.js 20 LTS (using secure subprocess piping)
            proc1 = subprocess.Popen(['curl', '-fsSL', 'https://deb.nodesource.com/setup_20.x'], 
                                   stdout=subprocess.PIPE)
            proc2 = subprocess.Popen(['sudo', '-E', 'bash', '-'], 
                                   stdin=proc1.stdout, stderr=subprocess.PIPE)
            proc1.stdout.close()
            _, stderr = proc2.communicate()
            if proc2.returncode != 0:
                raise subprocess.CalledProcessError(proc2.returncode, 'Node.js setup', stderr)
            self.run_command(['sudo', 'apt', 'install', '-y', 'nodejs'])
            return True
        except Exception as e:
            logger.error(f"Failed to install Node.js: {e}")
            return False

    def install(self) -> bool:
        logger.info("Installing Claude Code...")

        # First ensure Node.js is installed
        if not self._ensure_nodejs():
            return False

        try:
            self.run_command(['npm', 'install', '-g', '@anthropic-ai/claude-code'])
            logger.info("Claude Code installed successfully")
            logger.info("Configure your API key with: claude-code configure")
            return True
        except Exception as e:
            logger.warning(f"Claude Code installation failed: {e}")
            logger.info("Claude Code might not be publicly available yet")
            return False

    def uninstall(self) -> bool:
        try:
            self.run_command(['npm', 'uninstall', '-g', '@anthropic-ai/claude-code'])
            return True
        except Exception:
            return False


class DevToolsSetup:
    """Main setup orchestrator"""

    INSTALLERS = {
        'docker': DockerInstaller,
        'minikube': MinikubeInstaller,
        'kubectl': KubectlInstaller,
        'terraform': TerraformInstaller,
        'awscli': AWSCLIInstaller,
        'ttyd': TtydInstaller,
        'claude-code': ClaudeCodeInstaller,
    }

    def __init__(self, config: Dict):
        self.config = config
        self.tools: Dict[str, ToolInfo] = {}
        self._check_architecture()
        self._check_prerequisites()

    def _check_architecture(self):
        """Check if running on ARM architecture"""
        arch = platform.machine()
        if arch not in ['aarch64', 'arm64']:
            logger.warning(f"This script is optimized for ARM64, but you're running on {arch}")
            if not self.config.get('yes_to_all'):
                response = input("Continue anyway? [y/N]: ")
                if response.lower() != 'y':
                    logger.info("Installation cancelled")
                    sys.exit(0)

    def _check_prerequisites(self):
        """Install common dependencies"""
        logger.info("Installing prerequisites...")
        try:
            subprocess.run(['sudo', 'apt', 'update'], check=True)
            subprocess.run([
                'sudo', 'apt', 'install', '-y',
                'curl', 'wget', 'unzip', 'jq', 'python3', 'python3-pip',
                'gnupg', 'software-properties-common', 'apt-transport-https',
                'ca-certificates', 'lsb-release'
            ], check=True)
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to install prerequisites: {e}")
            sys.exit(1)

    def check_tools(self):
        """Check which tools are already installed"""
        logger.info("Checking installed tools...")

        for tool_name, installer_class in self.INSTALLERS.items():
            if tool_name in self.config.get('skip_tools', []):
                self.tools[tool_name] = ToolInfo(name=tool_name, skip=True)
                continue

            installer = installer_class(self.config)
            installed, version = installer.check_installed()
            self.tools[tool_name] = ToolInfo(
                name=tool_name,
                version=version,
                installed=installed
            )

    def install_tools(self):
        """Install or update tools"""
        tools_to_install = []

        for tool_name, tool_info in self.tools.items():
            if tool_info.skip:
                logger.info(f"Skipping {tool_name}")
                continue

            if tool_info.installed:
                logger.info(f"{tool_name} already installed: {tool_info.version}")
                if not self.config.get('reinstall') and not self.config.get('yes_to_all'):
                    response = input(f"Reinstall {tool_name}? [y/N]: ")
                    if response.lower() != 'y':
                        continue

            tools_to_install.append(tool_name)

        if self.config.get('parallel'):
            self._install_parallel(tools_to_install)
        else:
            self._install_sequential(tools_to_install)

    def _install_sequential(self, tools: List[str]):
        """Install tools one by one"""
        for tool_name in tools:
            installer = self.INSTALLERS[tool_name](self.config)
            if installer.install():
                self.tools[tool_name].installed = True
                _, version = installer.check_installed()
                self.tools[tool_name].version = version

    def _install_parallel(self, tools: List[str]):
        """Install tools in parallel"""
        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = {}
            for tool_name in tools:
                installer = self.INSTALLERS[tool_name](self.config)
                future = executor.submit(installer.install)
                futures[future] = (tool_name, installer)

            for future in as_completed(futures):
                tool_name, installer = futures[future]
                try:
                    success = future.result()
                    if success:
                        self.tools[tool_name].installed = True
                        _, version = installer.check_installed()
                        self.tools[tool_name].version = version
                except Exception as e:
                    logger.error(f"Failed to install {tool_name}: {e}")

    def print_summary(self):
        """Print installation summary"""
        print("\n" + "="*50)
        print("Installation Summary")
        print("="*50)

        for tool_name, tool_info in self.tools.items():
            status = "✓" if tool_info.installed else "✗"
            version = tool_info.version or "Not installed"
            if tool_info.skip:
                version = "Skipped"
            print(f"{status} {tool_name:<15} {version}")

        print("\n✓ Setup complete!")
        print("Note: You may need to restart your shell or run 'source ~/.bashrc'")

        if 'docker' in self.tools and self.tools['docker'].installed:
            groups = subprocess.check_output(['groups']).decode()
            if 'docker' not in groups:
                print("\n⚠️  You need to log out and back in for Docker group membership to take effect")

        if 'minikube' in self.tools and self.tools['minikube'].installed:
            print("\nTo start minikube: minikube start --driver=docker")


def main():
    parser = argparse.ArgumentParser(description="ARM Development Tools Setup")
    parser.add_argument('-y', '--yes', action='store_true', dest='yes_to_all',
                        help="Answer yes to all prompts")
    parser.add_argument('--reinstall', action='store_true',
                        help="Reinstall all tools even if already installed")
    parser.add_argument('--parallel', action='store_true',
                        help="Install tools in parallel (experimental)")
    parser.add_argument('--skip', nargs='+', dest='skip_tools', default=[],
                        help="Skip installation of specific tools")
    parser.add_argument('--only', nargs='+', dest='only_tools',
                        help="Only install specific tools")

    args = parser.parse_args()
    config = vars(args)

    # If --only is specified, skip all tools not in the list
    if config.get('only_tools'):
        all_tools = set(DevToolsSetup.INSTALLERS.keys())
        skip_tools = all_tools - set(config['only_tools'])
        config['skip_tools'] = list(skip_tools)

    setup = DevToolsSetup(config)

    try:
        setup.check_tools()
        setup.install_tools()
        setup.print_summary()
    except KeyboardInterrupt:
        logger.info("\nInstallation cancelled by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Setup failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

