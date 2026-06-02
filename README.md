# ApplyPro

> AI-Powered ATS Resume Scorer & Rewriter — Land more interviews with a resume optimized by AI.

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-green?logo=fastapi)
![Next.js](https://img.shields.io/badge/Next.js-14-black?logo=next.js)
![License](https://img.shields.io/badge/License-MIT-yellow)
![Cost](https://img.shields.io/badge/Hosting_Cost-$0/month-brightgreen)

## What is ApplyPro?

ApplyPro is a full-stack AI platform that helps job seekers optimize their resumes for Applicant Tracking Systems (ATS). Upload your resume, paste a job description, and get:

- **ATS Score (0-100)** with 5-category breakdown
- **Missing Keywords** that the job requires but your resume lacks
- **AI-Powered Rewrite** that naturally injects keywords and strengthens impact language
- **PDF Export** of your optimized resume
- **Job Match Ranking** — compare your resume against multiple job descriptions

## Architecture

```
Next.js 14 (Vercel) → FastAPI (EC2 t2.micro)
                          ├── HuggingFace Inference API (all ML)
                          │     ├── Keyword Extraction (BERT NER)
                          │     ├── Semantic Similarity (MiniLM)
                          │     └── Chat Completion (Mistral 7B)
                          ├── Neon PostgreSQL (free 512MB)
                          ├── AWS S3 (PDF storage, free 5GB)
                          ├── pdfminer + python-docx (text extraction)
                          └── Jinja2 + WeasyPrint (PDF generation)

Docker Compose + GitHub Actions CI/CD
Total cost: $0/month
```

## Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | Next.js 14, TypeScript, CSS (dark glassmorphism) |
| Backend | FastAPI, Python 3.11+, Pydantic, SQLAlchemy |
| ML/AI | HuggingFace Inference API (Mistral 7B, BERT NER, MiniLM) |
| Database | Neon PostgreSQL (free tier) |
| Storage | AWS S3 (free tier) |
| Auth | JWT (python-jose + bcrypt) |
| PDF | Jinja2 + WeasyPrint |
| DevOps | Docker Compose, GitHub Actions |

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Git

### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env   # Edit with your credentials
uvicorn app.main:app --reload
```

### Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

### Docker (Full Stack)
```bash
docker-compose up --build
```

## Environment Variables

Copy `.env.example` and fill in your values:

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | Neon PostgreSQL connection string |
| `JWT_SECRET` | Secret key for JWT tokens |
| `HF_API_TOKEN` | HuggingFace API token (free) |
| `AWS_ACCESS_KEY_ID` | AWS credentials for S3 |
| `AWS_SECRET_ACCESS_KEY` | AWS credentials for S3 |
| `AWS_S3_BUCKET` | S3 bucket name |

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/register` | Create new user |
| POST | `/auth/login` | Login, returns JWT |
| POST | `/score` | Score resume against JD |
| POST | `/rewrite` | Rewrite resume for JD |
| GET | `/report/{id}` | Get PDF report |
| GET | `/health` | Health check |

## License

MIT

## Author

**Rupesh** — [GitHub](https://github.com/rupesh23514)
