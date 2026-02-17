# Contributing to ARBR

Thank you for your interest in contributing to ARBR! We welcome contributions of all kinds.

## Getting Started

1. **Fork** the repository
2. **Clone** your fork:
   ```bash
   git clone https://github.com/techdehat/arbr.git
   cd arbr
   ```
3. **Install** in development mode:
   ```bash
   pip install -e ".[dev]"
   ```
4. **Run tests** to verify your setup:
   ```bash
   pytest tests/ -v
   ```

## Development Workflow

1. Create a feature branch from `main`:
   ```bash
   git checkout -b feature/your-feature-name
   ```
2. Make your changes
3. Add or update tests for new functionality
4. Run the full test suite:
   ```bash
   pytest tests/ -v
   ```
5. Run the demo to verify end-to-end:
   ```bash
   python examples/pricing_agent/demo.py
   ```
6. Commit and push:
   ```bash
   git add .
   git commit -m "feat: describe your change"
   git push origin feature/your-feature-name
   ```
7. Open a **Pull Request** against `main`

## Code Style

- **Type hints** on all function signatures (Python 3.10+)
- **Docstrings** on all public classes and methods
- Follow existing code patterns for consistency
- Keep the API simple — creating/reading ARBR files should remain 5–10 lines

## What to Contribute

### High Impact
- New insight/recommendation types
- Additional example agents (sales, inventory, finance)
- SDK ports (TypeScript, Go, Rust)
- Performance benchmarks

### Medium Impact
- Additional CLI commands
- Schema extensions
- Documentation improvements
- Test coverage improvements

### Always Welcome
- Bug fixes
- Typo corrections
- Better error messages

## Reporting Issues

When filing an issue, please include:
- Python version (`python --version`)
- ARBR version (`pip show arbr`)
- Minimal reproduction steps
- Full error traceback

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
