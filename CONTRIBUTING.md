# Contributing to Chronos-Feature-Mesh

First off, thank you for considering contributing to Chronos-Feature-Mesh! 🎉

## 🌟 How Can I Contribute?

### Reporting Bugs 🐛

Before creating bug reports, please check existing issues. When creating a bug report, include:

- **Clear title and description**
- **Steps to reproduce** the issue
- **Expected vs actual behavior**
- **Environment details** (OS, Python version, etc.)
- **Relevant logs or screenshots**

### Suggesting Enhancements 💡

Enhancement suggestions are welcome! Please provide:

- **Clear use case** for the enhancement
- **Detailed description** of the proposed functionality
- **Examples** of how it would work
- **Why this would be useful** to other users

### Pull Requests 🚀

1. **Fork the repository**
2. **Create a feature branch** (`git checkout -b feature/amazing-feature`)
3. **Make your changes**
4. **Add tests** for your changes
5. **Ensure all tests pass** (`pytest tests/ -v`)
6. **Run the auto-debug script** (`python run_auto_debug.py`)
7. **Format your code** (follow existing style)
8. **Commit with clear messages**
9. **Push to your fork**
10. **Open a Pull Request**

## 🧪 Development Setup

```bash
# Clone your fork
git clone https://github.com/your-username/chronos-feature-mesh.git
cd chronos-feature-mesh

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install development tools
pip install black isort mypy pylint pytest-cov

# Run tests
pytest tests/ -v --cov=app
```

## 📝 Code Style

- **Python**: Follow PEP 8 guidelines
- **Formatting**: Use `black` for code formatting
- **Imports**: Use `isort` for import sorting
- **Type hints**: Add type annotations where possible
- **Docstrings**: Use Google-style docstrings

```bash
# Format code
black app/ tests/
isort app/ tests/

# Check types
mypy app/

# Lint
pylint app/
```

## ✅ Testing Guidelines

- Write tests for all new features
- Maintain or improve test coverage
- Test edge cases and error conditions
- Use descriptive test names

```python
def test_feature_should_handle_edge_case():
    """Test that feature correctly handles empty input."""
    # Test implementation
```

## 📚 Documentation

- Update README.md if adding new features
- Add docstrings to all functions/classes
- Update QUICK_REFERENCE.md for new commands
- Include code examples where helpful

## 🎯 Feature Ideas

Looking for contribution ideas? Consider:

- **New built-in features** for common ML use cases
- **Performance optimizations** (Cython, async improvements)
- **Visualization tools** (graph visualization UI)
- **Additional cache backends** (Memcached, DynamoDB)
- **Monitoring integrations** (Prometheus, Grafana)
- **Additional export formats** for dependency graphs
- **CLI tool** for feature management
- **More comprehensive examples**

## 🔍 Code Review Process

1. All PRs will be reviewed by maintainers
2. Address review comments promptly
3. Keep PRs focused and reasonably sized
4. Be open to feedback and suggestions

## 📜 License

By contributing, you agree that your contributions will be licensed under the MIT License.

## 💬 Questions?

Feel free to open an issue for questions or start a discussion on GitHub Discussions.

---

**Thank you for contributing! 🙏**
