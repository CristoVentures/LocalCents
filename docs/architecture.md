# Architecture

LocalCents is designed with a strict decoupling between core business logic and interface layers. This ensures that the same parsing engine can be used by the CLI, a future API, or even automated worker processes.

## System Overview

```mermaid
graph TD
    CLI["cli.py\n(Typer + Rich)"] --> P["pipeline.py\n(Orchestrator)"]
    API["api.py\n(Future FastAPI)"] --> P
    
    P --> E["extractor.py\n(pdfplumber)"]
    P --> L["llm.py\n(LlmClient Protocol)"]
    P --> W["writer.py\n(Polars)"]
    
    E --> S["schemas.py\n(Pydantic v2)"]
    L --> S
    W --> S
    
    P --> CFG["config.py\n(Settings)"]
    L --> CFG
    
    E --> ERR["errors.py\n(Exceptions)"]
    L --> ERR
    P --> ERR
```

## Data Pipeline Flow

```mermaid
flowchart TD
    A["📄 Input PDF"] --> B{"detect_pdf_type()"}
    
    B -->|TEXT_BASED| C["extract_pages()"]
    B -->|IMAGE_BASED| X1["❌ ImageBasedPdfError"]
    B -->|PASSWORD_PROTECTED| X2["❌ PasswordProtectedError"]
    B -->|EMPTY| X3["❌ EmptyPdfError"]
    
    C --> D["Page 1..N: PageContent"]
    
    D --> G["parse_transactions()\nLlmClient Protocol + Pydantic schema"]
    
    G --> H{"Pydantic validation"}
    H -->|Valid| I["list of Transaction"]
    H -->|Invalid JSON| J["Retry up to 3x\n(error context fed back)"]
    J -->|Still fails| K["LlmParsingError\n(log + skip page)"]
    J -->|Succeeds| I
    
    I --> L["transactions_to_dataframe()"]
    L --> M["Sort by date"]
    M --> N["write_csv()"]
    N --> O["📊 ProcessingResult"]
    
    O --> CLI["cli.py → Rich panel"]
    O --> API["api.py → JSON response"]
```

## Date Ambiguity Resolution

The CLI provides a `--year` flag to resolve common date ambiguities in US bank statements (which often omit the year from transaction lines).

```mermaid
flowchart LR
    A["--year flag"] --> D{"Provided?"}
    D -->|Yes| E["Inject into system prompt:\n'Assume year 2025'"]
    D -->|No| F{"PDF text contains year?"}
    F -->|Yes| G["Parse year from\nstatement period"]
    F -->|No| H["Fall back to\ncurrent system year"]
    
    E --> Z["LLM outputs YYYY-MM-DD"]
    G --> Z
    H --> Z
```
