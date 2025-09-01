# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a comprehensive Python client library for GitLab's REST API v4, built using Test-Driven Development (TDD) methodology. The project aims to provide complete API coverage with a clean, intuitive interface following SOLID principles.

## Development Commands

### Testing
```bash
# Run full test suite with coverage
python -m pytest tests/ -v --cov=gitlab --cov-report=html

# Integration tests with real GitLab (requires credentials)
python -m pytest tests/integration/ -v --gitlab-token=<token>

# Generate and view coverage report
open htmlcov/index.html
```

### Code Quality
```bash
# Type checking
python -m mypy gitlab/ --strict

# Code formatting
python -m black gitlab/ tests/

# Import sorting
python -m isort gitlab/ tests/

# Linting
python -m flake8 gitlab/ --max-line-length=88
```

### Development Setup
```bash
# Install in development mode
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install
```

## Architecture

### Project Structure
- `gitlab/gitlab_client.py` - Main client class implementation
- `gitlab/endpoints/` - Modular API endpoint implementations
- `gitlab/exceptions.py` - Custom exception hierarchy  
- `gitlab/utils/` - Utilities and helpers
- `tests/unit/` - Unit tests (>90% coverage required)
- `tests/integration/` - Real GitLab API integration tests
- `PRPs/` - Project Requirements and Planning documents

### Core Design Patterns

**Clean Architecture**: The codebase follows a modular design with separation of concerns:
- Core HTTP session management in base client
- Endpoint-specific functionality in dedicated modules
- Universal pagination system
- Comprehensive error handling hierarchy

**TDD Methodology**: All features must be implemented using Test-Driven Development:
1. Write tests first based on API specifications
2. Implement code to pass tests
3. Refactor while maintaining coverage
4. Maintain >90% test coverage

### Key Components

**Base Client** (`gitlab_client.py`):
- HTTP session management with connection pooling
- Authentication via PRIVATE-TOKEN header
- Universal pagination (offset and keyset)
- Error handling and retry logic
- URL encoding for special characters

**API Coverage**:
- Projects API (CRUD operations, settings, metadata)
- Repository Files (read, write, delete with binary support)
- Users & Groups (management and permissions)
- Issues & Merge Requests (workflow automation)
- CI/CD Pipelines (trigger, monitor, manage)
- Advanced features (webhooks, deploy keys, protected branches)

### Implementation Guidelines

**Code Standards**:
- Follow SOLID, DRY, KISS, Clean Code principles
- Complete type hints for IDE support
- Comprehensive docstrings with examples
- English for all code and documentation (despite Portuguese specs)
- Never create temporary files outside of `./tmp/` if needed

**Error Handling**:
- Custom exception hierarchy for different error types
- Include request context in error messages
- Never expose authentication tokens in logs
- Proper HTTP status code handling

**Performance**:
- Persistent HTTP sessions for connection reuse
- Streaming for large response payloads
- Memory-efficient pagination handling
- Thread-safe implementation

## Testing Strategy

**Unit Tests**: Test individual methods and functions in isolation
**Integration Tests**: Test against real GitLab instance using credentials from `PRPs/exemplos/credencias.txt`
**Coverage Requirements**: >90% code coverage mandatory
**TDD Process**: Tests written before implementation for all new features

## API Reference

The implementation covers GitLab's REST API v4 with emphasis on:
- Complete endpoint coverage
- Proper URL encoding (`urllib.parse.quote()`)
- Boolean field handling (null treated as false)
- Resource ID vs IID handling
- Rate limiting with exponential backoff
- Session persistence and connection pooling

## Development Notes

- Base implementation exists in `PRPs/exemplos/gitlab_client.py`
- Test credentials available in `PRPs/exemplos/credencias.txt`
- Detailed specifications in `PRPs/01-gitlab-client-core.md`
- All artifacts must be in English despite Portuguese planning docs
- Focus on defensive security practices - no malicious code assistance

---

**NÃO GERE SCRIPTS E RECURSOS TEMPORÁRIOS OU PARA TESTES NA ESTRUTURA DE PASTAS DO PROJETO, USE A PASTA ./tmp PRA ESSE FIM**