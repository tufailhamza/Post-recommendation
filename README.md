# Ariadne Recommendation Service

A FastAPI microservice that provides intelligent recommendations for clinicians and posts using OpenAI embeddings for semantic matching.

## Features

- **Clinician Recommendations**: Rank clinicians based on query relevance and platform activity using OpenAI embeddings
- **Post Recommendations**: Personalized post ranking for caretakers using semantic similarity, location, format, and recency
- **OpenAI Embeddings**: Advanced semantic matching using `text-embedding-3-small` model
- **Comprehensive Scoring**: Multi-factor scoring algorithms with tunable weights
- **RESTful API**: Clean FastAPI endpoints with automatic documentation

## Architecture

```
app/
├── main.py                 # FastAPI application entry point
├── config.py              # Configuration and settings
├── models/
│   ├── __init__.py
│   └── schemas.py         # Pydantic models
├── routers/
│   ├── __init__.py
│   ├── clinician_router.py # Clinician recommendation endpoints
│   └── post_router.py     # Post recommendation endpoints
├── services/
│   ├── __init__.py
│   ├── clinician_service.py # Clinician recommendation logic
│   └── post_service.py    # Post recommendation logic
└── utils/
    ├── __init__.py
    ├── embeddings.py      # OpenAI embeddings service
    ├── scoring.py         # Scoring algorithms
    └── regions.py         # US regional mappings
```

## Installation

1. **Clone the repository**

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Set up environment variables**
```bash
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

4. **Run the server**
```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

## API Documentation

Once the server is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## API Endpoints

### Clinician Recommendations

#### POST `/api/v1/clinicians/recommendations`
Get ranked clinician recommendations based on a query.

**Request Body:**
```json
{
  "query": "My child has autism and needs help with speech therapy",
  "limit": 10
}
```

**Response:**
```json
{
  "query": "My child has autism...",
  "recommendations": [
    {
      "clinician": {...},
      "score": 8.5,
      "relevance_score": 7.2,
      "activity_score": 1.3,
      "semantic_similarity": 0.89,
      ...
    }
  ],
  "total_clinicians": 50,
  "processing_time_ms": 1250.5
}
```

#### POST `/api/v1/clinicians/`
Add a new clinician to the system.

#### GET `/api/v1/clinicians/`
List all clinicians.

#### GET `/api/v1/clinicians/{clinician_id}`
Get a specific clinician.

### Post Recommendations

#### POST `/api/v1/posts/recommendations`
Get ranked post recommendations for a user.

**Request Body:**
```json
{
  "user": {
    "user_id": "user123",
    "type": "caretaker",
    "preferences": ["autism", "speech therapy"],
    "state": "California"
  },
  "limit": 20,
  "preference_mappings": {
    "autism": ["autism spectrum", "ASD"],
    "speech therapy": ["speech", "communication"]
  }
}
```

**Response:**
```json
{
  "user": {...},
  "recommendations": [
    {
      "post": {...},
      "score": 6.8,
      "relevance_score": 2.1,
      "expertise_match_score": 1.0,
      "location_score": 1.0,
      "format_score": 2.0,
      "recency_score": 0.7,
      "semantic_similarity": 0.85
    }
  ],
  "total_posts": 100,
  "processing_time_ms": 890.2
}
```

#### POST `/api/v1/posts/`
Add a new post to the system.

#### GET `/api/v1/posts/`
List all posts.

#### GET `/api/v1/posts/{post_id}`
Get a specific post.

## Scoring Algorithms

### Clinician Recommendation Scoring

The final score is calculated as:
```
score = (w_r × R) + (w_a × A)
```

Where:
- **R (Relevance)**: Semantic similarity between query and clinician expertise/tags
- **A (Activity)**: Login recency + response time

Default weights: `w_r = 3.0`, `w_a = 1.0`

### Post Recommendation Scoring

The final score is calculated as:
```
score = w_r × R + w_e × E + w_l × L + w_f × F + w_d × D
```

Where:
- **R**: Preference relevance (semantic matching)
- **E**: Expertise match
- **L**: Location match
- **F**: Format weight (video > image > text)
- **D**: Recency decay

Default weights: `w_r = 2`, `w_e = 1`, `w_l = 1`, `w_f = 2`, `w_d = 1`

## Configuration

All scoring weights and parameters can be configured via environment variables in `.env`. See `.env.example` for all available options.

## OpenAI Embeddings

The service uses OpenAI's `text-embedding-3-small` model for semantic similarity calculations. Embeddings are:
- Generated for queries, expertise areas, and post tags
- Compared using cosine similarity
- Cached where possible to reduce API calls

## Development

### Running Tests
```bash
# Add tests as needed
pytest
```

### Code Structure
- **Models**: Pydantic schemas for request/response validation
- **Services**: Business logic for recommendations
- **Routers**: FastAPI route handlers
- **Utils**: Reusable utilities (embeddings, scoring, regions)

## Production Considerations

1. **Database**: Replace in-memory storage with a proper database (PostgreSQL, MongoDB, etc.)
2. **Caching**: Implement Redis for embedding caching
3. **Rate Limiting**: Add rate limiting for API endpoints
4. **Authentication**: Add authentication/authorization
5. **Monitoring**: Add logging and monitoring (Prometheus, etc.)
6. **Error Handling**: Enhanced error handling and retry logic
7. **Batch Processing**: Optimize batch embedding calls

## License

MIT

