# Example Scripts

## test_api.py

A sample script to test the recommendation API endpoints.

### Usage

1. Start the FastAPI server:
```bash
uvicorn app.main:app --reload
```

2. In another terminal, run the test script:
```bash
python examples/test_api.py
```

The script will:
- Create sample clinicians and posts
- Test clinician recommendations
- Test post recommendations
- Display results with scores and breakdowns

### Prerequisites

- Server must be running on `http://localhost:8000`
- OpenAI API key must be configured in `.env`
- Required Python packages installed (`requests`)

