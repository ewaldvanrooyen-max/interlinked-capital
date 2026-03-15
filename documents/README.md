# MLC Document Management System

Document tracking system for Metal Link Capital credit assessments.

## Quick Start

```bash
# Initialize database (first time only)
python3 documents.py init

# Add a document
python3 documents.py add --name "Client ID" --type "ID" --client "CLIENT001" --file "/path/to/file.pdf"

# List documents (all or filtered)
python3 documents.py list
python3 documents.py list --client CLIENT001
python3 documents.py list --status pending

# Check document status
python3 documents.py status <id>

# Update document status (verification workflow)
python3 documents.py verify <id> --status received
python3 documents.py verify <id> --status verified --notes "Verified"

# Show valid document types
python3 documents.py types
```

## Document Types
- ID
- Proof of Address
- Bank Statement
- Business Registration
- Tax Doc
- Credit Assessment
- Contract

## Statuses
- `pending` - Awaiting submission
- `received` - Received, pending verification
- `verified` - Verified and approved

## Database
Stored in: `documents.db` (SQLite)
