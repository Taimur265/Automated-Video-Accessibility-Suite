# Automated Video Accessibility Suite

A comprehensive platform for making video content accessible to all audiences through automated captioning, audio descriptions, translations, and compliance checking.

## Features

- **Advanced Captioning System**
  - High-accuracy speech-to-text using Whisper
  - Speaker identification and labeling
  - Sound effect descriptions
  - Multiple caption formats (SRT, VTT, SCC, TTML)
  - Timeline-based caption editor

- **Audio Description Generation**
  - AI analysis of visual content
  - Automatic description script generation
  - Text-to-speech audio description track
  - Timing optimization to fit between dialogue

- **Multi-Language Translation**
  - Subtitle translation to 50+ languages
  - Cultural adaptation support
  - Translation memory for consistency

- **Accessibility Compliance Checker**
  - WCAG guidelines compliance
  - FCC requirements checking
  - Caption accuracy scoring
  - Compliance report generation

## Tech Stack

### Backend
- FastAPI
- SQLAlchemy (async)
- PostgreSQL
- OpenAI Whisper
- Celery + Redis

### Frontend
- React 18
- TypeScript
- TailwindCSS
- React Query
- Zustand

## Prerequisites

- Python 3.10+
- Node.js 18+
- PostgreSQL 14+
- Redis
- FFmpeg

## Setup

### Backend

1. Create a virtual environment:
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Set up environment variables:
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

4. Create the database:
   ```bash
   createdb accessibility_suite
   ```

5. Run the server:
   ```bash
   uvicorn app.main:app --reload
   ```

### Frontend

1. Install dependencies:
   ```bash
   cd frontend
   npm install
   ```

2. Start the development server:
   ```bash
   npm run dev
   ```

3. Open http://localhost:3000 in your browser

## Docker Setup

For quick deployment using Docker:

```bash
docker-compose up -d
```

This will start:
- PostgreSQL database
- Redis
- Backend API server
- Frontend application

## API Documentation

Once the backend is running, access the API documentation at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/routes/      # API endpoints
│   │   ├── core/            # Configuration
│   │   ├── db/              # Database setup
│   │   ├── models/          # SQLAlchemy models
│   │   ├── schemas/         # Pydantic schemas
│   │   └── services/        # Business logic
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── services/        # API client
│   │   ├── store/           # Zustand store
│   │   └── types/           # TypeScript types
│   └── package.json
│
└── README.md
```

## Usage

1. Create a new project from the Dashboard
2. Upload a video file to the project
3. Start transcription to generate captions
4. Edit captions in the timeline-based editor
5. Export captions in your preferred format
6. Run compliance checks for accessibility standards

## API Endpoints

### Projects
- `POST /api/projects/` - Create project
- `GET /api/projects/` - List projects
- `GET /api/projects/{id}` - Get project
- `POST /api/projects/{id}/upload` - Upload video

### Transcription
- `POST /api/transcription/start` - Start transcription
- `GET /api/transcription/{id}` - Get transcription
- `POST /api/transcription/{id}/export` - Export captions

### Translation
- `GET /api/translation/languages` - Get supported languages
- `POST /api/translation/` - Create translation

### Compliance
- `POST /api/compliance/check` - Run compliance check
- `GET /api/compliance/{id}` - Get report

## Configuration

### Whisper Models

Available Whisper model sizes (set in .env):
- `tiny` - Fastest, lowest accuracy
- `base` - Good balance (default)
- `small` - Better accuracy
- `medium` - High accuracy
- `large` - Best accuracy, slowest

### Supported Languages

The translation service supports 50+ languages including:
- English, Spanish, French, German, Italian
- Portuguese, Russian, Japanese, Korean
- Chinese (Simplified/Traditional)
- Arabic, Hindi, and many more

## License

MIT
