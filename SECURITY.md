# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| main    | :white_check_mark: |

## Reporting a Vulnerability

If you discover a security vulnerability, please follow these steps:

1. **DO NOT** open a public issue
2. Email the maintainers with details of the vulnerability
3. Include steps to reproduce if possible
4. Allow reasonable time for a fix before public disclosure

## Security Best Practices

When using this project:

1. **Review mounted volumes**: The dev containers mount several host directories. Review these before running:
   - `~/.ssh` (read-only)
   - `~/.gitconfig` (read-only)
   - `~/.aws` (read-write) - Contains AWS credentials
   - `~/.kube` (read-write) - Contains Kubernetes configs

2. **Use secrets management**: Never hardcode credentials in configuration files

3. **Review network access**: Containers may have network access to your host

4. **Update regularly**: Keep your container images and tools up to date

## Known Security Considerations

- SSH keys are mounted read-only but are still accessible to containers
- AWS and Kubernetes configurations are mounted with write access
- Container runs with user privileges, not root
- Docker socket may be mounted for Docker-in-Docker functionality