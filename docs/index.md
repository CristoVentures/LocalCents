# LocalCents

Privacy-first, local-only Python application for converting bank PDF statements to structured CSV data.

## Features

- **Decoupled Architecture**: Core business logic is strictly separated from the interface layer.
- **Local LLM Powered**: Uses Ollama and `gemma4:26b` for spatial text reasoning.
- **Privacy First**: Financial data never leaves your machine.
- **Developer Grade**: Parallel quality gates, strict typing, and high test coverage.

## Quick Start

```bash
# Install dependencies
make setup

# Convert a statement
localcents convert statement.pdf --year 2025
```
