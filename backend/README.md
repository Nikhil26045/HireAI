# HireAI Backend

FastAPI backend for the HireAI recruitment platform.

## Prerequisites

- Python 3.10+
- PostgreSQL 16
- FFmpeg
- Git

## Local Setup

### 1. Activate the virtual environment

From the project root:

```bash
source .venv/bin/activate
```

### 2. Install dependencies

```bash
cd backend
python -m pip install -r requirements.txt
```

### 3. Configure environment variables

Ensure the backend `.env` file contains the required configuration:

- `DATABASE_URL`
- `JWT_SECRET_KEY`
- `JWT_ALGORITHM`
- `ACCESS_TOKEN_EXPIRE_MINUTES`

Do not commit `.env` or expose secret values.

### 4. Apply database migrations

Run from the backend directory:

```bash
alembic upgrade head
```

### 5. Start the backend server

```bash
uvicorn app.main:app --reload --port 8001
```

## API Documentation

Once the server is running:

- API root: http://127.0.0.1:8001/
- Health check: http://127.0.0.1:8001/health
- Swagger documentation: http://127.0.0.1:8001/docs

## Speech Processing

The project uses Faster-Whisper version 1.2.1.

FFmpeg must be installed and available in PATH for relevant audio/video processing workflows.

## Development Notes

- Run backend commands from the `backend` directory.
- Keep environment secrets out of source control.
- Update `requirements.txt` when dependencies change.
- Apply Alembic migrations when database schemas change.