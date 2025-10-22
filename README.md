# Bank Statement ETL Pipeline

Extract and store financial data from bank statement PDFs. 100% local processing - no data leaves your machine.

## Features

- 📄 **PDF Extraction**: Extract table data using pdfplumber (local only)
- 💾 **SQLite Database**: Store transactions with flexible schema
- 🌐 **Web Interface**: Review data before database insertion (FastAPI)
- 🔒 **Privacy**: All processing runs locally on your machine

## Installation

Using [UV](https://github.com/astral-sh/uv) for dependency management:

```bash
# Install UV (if not already installed)
pip install uv

# Clone and install dependencies
git clone <your-repo>
cd data_extractor
uv sync
```

## Usage

### Web Interface (Recommended)

```bash
uv run python -m src.web_app
```

Then open http://127.0.0.1:8000 and upload your PDF.

### Command Line

```bash
# Extract PDF and show results
uv run python -m src.main data/input/statement.pdf

# Auto-approve and insert into database
uv run python -m src.main data/input/statement.pdf --auto-approve
```

## Project Structure

```
data_extractor/
├── src/
│   ├── pdf_extractor.py    # Extract tables from PDFs
│   ├── database.py          # SQLite operations
│   ├── web_app.py           # FastAPI web interface
│   └── main.py              # CLI orchestration
├── config/
│   └── category_mappings.json  # Category mapping config (currently unused)
├── data/
│   ├── input/               # Place PDFs here
│   └── output/              # Database location
└── pyproject.toml           # Project configuration
```

## Database Schema

Flexible schema that stores:
- `date`: Transaction date
- `amount`: Transaction amount
- `category`: Category (if available)
- `description`: Description (if available)
- `data_json`: All columns stored as JSON
- `created_at`: Timestamp

## How It Works

1. **Extract**: pdfplumber extracts the largest table from PDF
2. **Store**: Data is inserted into SQLite database with flexible schema
3. **Review**: Web interface allows preview before insertion

## Privacy

✅ **100% Local**: PDF extraction, database storage, and web interface all run on your machine  
✅ **No External APIs**: No data is sent to any external services  
✅ **SQLite**: Database stored locally at `data/output/transactions.db`

## Development

```bash
# Run tests
uv run pytest

# Format code
uv run black src/

# Type checking
uv run mypy src/
```

## Future Enhancements

- Data analysis and visualization
- Pattern recognition
- Budget tracking
- Export to Excel/CSV

## License

MIT
