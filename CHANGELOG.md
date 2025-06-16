# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial open source release
- Multi-platform support (Linux, macOS, Windows)
- Orbstack VM automation for macOS
- Minikube support for local Kubernetes
- Dev Container configurations
- Bootstrap scripts for all platforms
- Comprehensive documentation
- Security policy and contribution guidelines
- Configuration file support to avoid hardcoded values
- GitHub SSH key fetching feature

### Changed
- Removed hardcoded GitHub usernames
- Made repository URLs configurable
- Improved security with configurable mount points

### Security
- Added .gitignore for sensitive files
- Implemented read-only mounts for SSH keys
- Added security warnings for AWS/Kubernetes config mounts

## [0.1.0] - 2024-XX-XX

- Initial development version (pre-release)