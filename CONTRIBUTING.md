# Contributing to DevContainer Automation

Thank you for your interest in contributing! This project welcomes contributions from everyone.

## How to Contribute

### Reporting Issues
- Check if the issue already exists
- Include steps to reproduce
- Include system information (OS, Docker version, etc.)
- Include relevant logs or error messages

### Submitting Pull Requests
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Add tests if applicable
5. Update documentation
6. Commit your changes (`git commit -m 'Add amazing feature'`)
7. Push to the branch (`git push origin feature/amazing-feature`)
8. Open a Pull Request

### Development Setup
```bash
# Clone your fork
git clone https://github.com/YOUR_USERNAME/devcontainer-automation
cd devcontainer-automation

# Install development dependencies
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt

# Run tests
python3 -m pytest

# Run linting
python3 -m pylint *.py
```

## Code Style
- Follow PEP 8 for Python code
- Use meaningful variable and function names
- Add docstrings to functions and classes
- Keep functions focused and small
- Add type hints where appropriate

## Testing
- Write tests for new features
- Ensure all tests pass before submitting PR
- Test on multiple platforms if possible
- Include integration tests for complex features

## Documentation
- Update README.md for user-facing changes
- Update docstrings for API changes
- Add examples for new features
- Keep documentation clear and concise

## Security
- Never commit secrets or credentials
- Use environment variables for configuration
- Review security implications of changes
- Report security issues privately to maintainers

## Pull Request Process
1. Ensure your PR has a clear title and description
2. Reference any related issues
3. Ensure CI checks pass
4. Request review from maintainers
5. Address review feedback promptly
6. Squash commits if requested

## Community Guidelines
- Be respectful and inclusive
- Welcome newcomers and help them get started
- Focus on constructive criticism
- Assume good intentions

## Questions?
Feel free to open an issue for any questions about contributing!