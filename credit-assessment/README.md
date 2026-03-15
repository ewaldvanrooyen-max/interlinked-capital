# MLC Credit Assessment

Credit assessment tool for Metal Link Capital.

## Setup

The tool uses Python 3 and SQLite (built-in). No additional dependencies required.

## Usage

### Run a new assessment

```bash
python3 mlc-credit.py
# or
~/openclaw/scripts/mlc-credit
```

### List recent assessments

```bash
python3 mlc-credit.py list
python3 mlc-credit.py list 20  # specify limit
```

### View assessment details

```bash
python3 mlc-credit.py view <id>
```

## Assessment Scoring

| Factor | Points |
|--------|--------|
| **Revenue** | 0-35 |
| **Debt-to-Income** | 0-35 |
| **Credit Score** | 0-30 |

### Risk Categories

- **Low**: Score ≥ 70
- **Medium**: Score 45-69
- **High**: Score < 45

### Recommendations

- **Approve**: Score ≥ 70, Low risk
- **Review**: Score 45-69, Medium risk
- **Decline**: Score < 45, High risk

## Database

Assessments are stored in: `~/Eman_Records/mlc/credit-assessment/mlc/credit-assessments.db`
