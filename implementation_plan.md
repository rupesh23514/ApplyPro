# ApplyPro — AI-Powered ATS Resume Scorer & Rewriter

A production-grade, **$0/month** portfolio project: score resumes against job descriptions, get detailed ATS feedback, and auto-rewrite resumes for better matching — all powered by HuggingFace's free Mistral API.

## Architecture (Simplified)

```mermaid
graph TD
    A["Next.js 14 Frontend<br/>Vercel Free Tier"] -->|API calls| B["FastAPI Backend<br/>EC2 t2.micro / Railway Free"]
    B --> C["HuggingFace Inference API<br/>All ML — Free Tier"]
    B --> D["Neon PostgreSQL<br/>512MB Free"]
    B --> E["AWS S3<br/>PDF Storage 5GB Free"]
    B --> F["pdfminer / python-docx<br/>Local Text Extraction"]
    B --> G["Jinja2 + WeasyPrint<br/>Local PDF Generation"]
    C --> H["Token Classification<br/>Keyword Extraction"]
    C --> I["Sentence Similarity<br/>JD Matching"]
    C --> J["Mistral Chat<br/>Feedback + Rewrite"]
    K["GitHub Actions CI/CD"] -->|test → lint → build → deploy| B
    L["Docker Compose"] --> B
```

### What was removed (and why)

| Removed | Replaced with | Reason |
|---------|---------------|--------|
| AWS API Gateway | Direct FastAPI CORS | No portfolio value, adds complexity |
| AWS SQS | FastAPI `BackgroundTasks` | Same result, zero AWS setup |
| AWS CloudWatch | Console logging + health endpoint | Nobody checks logs in a portfolio demo |
| Redis (sessions) | JWT is stateless | Redundant — JWT doesn't need session store |
| Local spaCy `lg` model (560MB) | HuggingFace API | t2.micro has only 1GB RAM |
| Local sentence-transformers (420MB) | HuggingFace API | t2.micro has only 1GB RAM |

---

## ML Pipeline Design

### Pipeline 1 — ATS Scorer

```
📄 Resume (PDF/DOCX) + 📋 Job Description (text)
    ↓
🔍 pdfminer / python-docx → extract resume text (local, ~2MB)
    ↓
┌──────────────────── HuggingFace API (free) ────────────────────┐
│                                                                 │
│  Step 1: Keyword Extraction                                     │
│  POST /models/dslim/bert-base-NER                               │
│  → Extract skills, tools, job titles from resume + JD            │
│                                                                 │
│  Step 2: Semantic Similarity                                    │
│  POST /models/sentence-transformers/all-MiniLM-L6-v2            │
│  → Cosine similarity between resume sections and JD             │
│                                                                 │
│  Step 3: Detailed Analysis (Mistral)                            │
│  POST /models/mistralai/Mistral-7B-Instruct-v0.3               │
│  → Generate section-wise feedback + suggestions                 │
└─────────────────────────────────────────────────────────────────┘
    ↓
📊 Structured Score Response:
{
  "overall_score": 72,
  "breakdown": {
    "keyword_match": 85,
    "skills_gap": 60,
    "experience_relevance": 75,
    "formatting_score": 90,
    "impact_language": 50
  },
  "missing_keywords": ["kubernetes", "CI/CD", "agile"],
  "suggestions": [
    "Add quantified achievements to experience section",
    "Include relevant certifications"
  ],
  "section_scores": {
    "skills": { "score": 80, "feedback": "..." },
    "experience": { "score": 65, "feedback": "..." },
    "education": { "score": 90, "feedback": "..." }
  }
}
```

### Pipeline 2 — Resume Rewriter

```
📄 Resume text + 📋 Target JD + 📊 ATS Score results
    ↓
┌──────────────────── HuggingFace Mistral (free) ────────────────┐
│                                                                 │
│  Step 1: Parse resume into structured sections                  │
│  → Pydantic model: name, contact, skills, experience, edu      │
│                                                                 │
│  Step 2: Rewrite each section for ATS optimization              │
│  → Inject missing keywords naturally                            │
│  → Strengthen action verbs + add quantified results             │
│  → Tailor experience bullets to match JD                        │
│                                                                 │
│  Step 3: Return structured JSON                                 │
│  → Before/after diff for each section                           │
└─────────────────────────────────────────────────────────────────┘
    ↓
📝 Structured Rewrite Response:
{
  "sections": {
    "summary": { "original": "...", "rewritten": "..." },
    "skills": { "original": [...], "rewritten": [...], "added": [...] },
    "experience": [
      { "original": "Worked on backend", 
        "rewritten": "Engineered scalable REST APIs serving 10K+ requests..." }
    ]
  }
}
    ↓
📄 Jinja2 template + WeasyPrint → PDF export (local)
    ↓
☁️ Upload to S3 → return download link
```

### Bonus Feature — Job Match Ranking

```
📄 One Resume → [ JD₁, JD₂, JD₃ ]
    ↓
Cosine similarity loop via HuggingFace API
    ↓
📊 Ranked results:
  JD₃: 91% match ★
  JD₁: 85% match
  JD₂: 62% match
```

Minimal extra code, big visual impact on dashboard.

---

## Project Structure

```
ApplyPro/
├── frontend/                      # Next.js 14 App Router
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx         # Root layout + dark theme
│   │   │   ├── page.tsx           # Landing page (hero + features)
│   │   │   ├── globals.css        # Design system
│   │   │   ├── dashboard/
│   │   │   │   └── page.tsx       # Score history + radar charts
│   │   │   ├── score/
│   │   │   │   └── page.tsx       # Upload + score resume
│   │   │   ├── rewrite/
│   │   │   │   └── page.tsx       # Before/after diff view
│   │   │   ├── report/
│   │   │   │   └── page.tsx       # PDF preview + download
│   │   │   ├── login/
│   │   │   │   └── page.tsx
│   │   │   └── register/
│   │   │       └── page.tsx
│   │   ├── components/
│   │   │   ├── Navbar.tsx
│   │   │   ├── Footer.tsx
│   │   │   ├── ScoreCard.tsx      # Animated score gauge
│   │   │   ├── RadarChart.tsx     # 5-axis breakdown chart
│   │   │   ├── ResumeUploader.tsx # Drag-drop file upload
│   │   │   ├── DiffViewer.tsx     # Before/after resume diff
│   │   │   ├── HistoryTable.tsx   # Past scores list
│   │   │   ├── JobMatcher.tsx     # Multi-JD ranking
│   │   │   └── ProtectedRoute.tsx
│   │   ├── lib/
│   │   │   ├── api.ts             # Axios client + interceptors
│   │   │   └── auth.ts            # JWT token helpers
│   │   └── types/
│   │       └── index.ts           # TypeScript interfaces
│   ├── public/
│   ├── next.config.js
│   ├── package.json
│   └── tsconfig.json
│
├── backend/                       # FastAPI Python
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                # App entry, CORS, routers
│   │   ├── config.py              # pydantic-settings
│   │   ├── database.py            # SQLAlchemy + Neon
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   └── resume.py
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── resume.py
│   │   │   └── score.py
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py            # /auth/register, /auth/login
│   │   │   ├── score.py           # POST /score
│   │   │   ├── rewrite.py         # POST /rewrite
│   │   │   └── report.py          # GET /report/{id}
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── huggingface.py     # HF API client (all ML calls)
│   │   │   ├── ats_scorer.py      # Scoring logic + HF calls
│   │   │   ├── resume_parser.py   # PDF/DOCX text extraction
│   │   │   ├── resume_rewriter.py # Rewrite logic + HF calls
│   │   │   ├── pdf_generator.py   # Jinja2 + WeasyPrint
│   │   │   └── s3_service.py      # AWS S3 upload/download
│   │   ├── middleware/
│   │   │   ├── __init__.py
│   │   │   └── auth.py            # JWT dependency
│   │   ├── templates/
│   │   │   └── resume_template.html
│   │   └── utils/
│   │       ├── __init__.py
│   │       └── security.py        # JWT + bcrypt
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── test_auth.py
│   │   ├── test_score.py
│   │   └── test_rewrite.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── alembic/
│       ├── alembic.ini
│       └── versions/
│
├── docker-compose.yml             # FastAPI single service
├── .github/
│   └── workflows/
│       └── deploy.yml             # CI/CD pipeline
├── .env.example
├── .gitignore
└── README.md
```

---

## Phased Build Plan

### Phase 1: Scaffolding & Backend Core
> Git commit: `feat: project scaffolding and auth system`

| File | What |
|------|------|
| `README.md` | Project description, arch diagram, setup |
| `.gitignore` | Python + Node + env exclusions |
| `.env.example` | All env var templates |
| `backend/requirements.txt` | fastapi, uvicorn, sqlalchemy, pydantic, pdfminer.six, python-docx, jinja2, weasyprint, boto3, python-jose, passlib, httpx, alembic, pytest |
| `backend/app/config.py` | Pydantic Settings (DB_URL, HF_TOKEN, JWT_SECRET, S3 config) |
| `backend/app/database.py` | SQLAlchemy engine → Neon PostgreSQL (SQLite fallback for dev) |
| `backend/app/models/user.py` | User model (id, email, hashed_password, created_at) |
| `backend/app/models/resume.py` | Resume model (id, user_id, filename, s3_key, scores JSON, rewrite JSON, created_at) |
| `backend/app/schemas/*` | Pydantic request/response schemas |
| `backend/app/utils/security.py` | JWT create/verify, bcrypt hash/verify |
| `backend/app/middleware/auth.py` | `get_current_user` dependency |
| `backend/app/main.py` | FastAPI app, CORS, health check, router mounts |
| `backend/app/routers/auth.py` | POST `/auth/register`, POST `/auth/login` |

---

### Phase 2: ATS Scoring Pipeline
> Git commit: `feat: ATS scoring pipeline with HuggingFace`

| File | What |
|------|------|
| `backend/app/services/huggingface.py` | Unified HF API client: `extract_keywords()`, `compute_similarity()`, `chat_completion()` with retry + rate limit handling |
| `backend/app/services/resume_parser.py` | `parse_pdf()` via pdfminer, `parse_docx()` via python-docx, `clean_text()` normalizer |
| `backend/app/services/ats_scorer.py` | `score_resume(resume_text, jd_text)` → calls HF client for keyword extraction, similarity scoring, Mistral analysis → returns 5-category breakdown |
| `backend/app/routers/score.py` | POST `/score` — accepts file upload + JD text, returns structured score JSON |

---

### Phase 3: Resume Rewriter Pipeline
> Git commit: `feat: resume rewriter with PDF export`

| File | What |
|------|------|
| `backend/app/services/resume_rewriter.py` | `rewrite_resume(resume_text, jd_text, score_result)` → Mistral structured output → section-by-section rewrite with before/after |
| `backend/app/services/pdf_generator.py` | `generate_pdf(rewrite_data)` → Jinja2 render → WeasyPrint → PDF bytes |
| `backend/app/services/s3_service.py` | `upload_pdf()`, `get_download_url()` — pre-signed URLs |
| `backend/app/templates/resume_template.html` | Professional ATS-friendly resume template |
| `backend/app/routers/rewrite.py` | POST `/rewrite` — rewrite resume, return structured diff |
| `backend/app/routers/report.py` | GET `/report/{id}` — generate + return PDF |

---

### Phase 4: Docker & Infrastructure
> Git commit: `feat: Docker and deployment config`

| File | What |
|------|------|
| `backend/Dockerfile` | Multi-stage Python image, install WeasyPrint deps |
| `docker-compose.yml` | FastAPI service with env vars, port mapping |
| `backend/alembic/` | Database migration setup |

---

### Phase 5: Next.js 14 Frontend
> Git commit: `feat: Next.js frontend with dashboard`

**Design system**: Dark theme, glassmorphism cards, vibrant gradient accents (purple → cyan), micro-animations, Inter font.

| Page | Features |
|------|----------|
| **Landing** (`/`) | Animated hero with gradient text, feature cards with hover effects, CTA buttons, demo section |
| **Login** (`/login`) | Glass card form, JWT auth, redirect to dashboard |
| **Register** (`/register`) | Glass card form, validation, auto-login |
| **Dashboard** (`/dashboard`) | Score history table, radar chart (5-axis breakdown), recent scores, quick actions |
| **Score** (`/score`) | Drag-drop file uploader, JD textarea, animated score reveal with gauge, breakdown cards |
| **Rewrite** (`/rewrite`) | Side-by-side diff viewer (original vs rewritten), section tabs, download PDF button |
| **Report** (`/report/[id]`) | Full PDF preview embed, download button, share link |

| Component | Purpose |
|-----------|---------|
| `Navbar` | Glass navbar, auth state, active page indicator |
| `ScoreCard` | Animated circular gauge (0-100) with color coding |
| `RadarChart` | 5-axis breakdown (Canvas/SVG) |
| `ResumeUploader` | Drag-drop zone with file preview |
| `DiffViewer` | Side-by-side before/after with highlighted changes |
| `HistoryTable` | Sortable table with score badges |
| `JobMatcher` | Multi-JD input → ranked results |

---

### Phase 6: CI/CD
> Git commit: `feat: GitHub Actions CI/CD pipeline`

| File | What |
|------|------|
| `.github/workflows/deploy.yml` | Trigger on push to `main`: run pytest → run lint → build Docker → SSH deploy to EC2 |

---

## Environment Variables

```env
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@neon-host/applypro

# JWT
JWT_SECRET=your-secret-key
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=1440

# HuggingFace
HF_API_TOKEN=hf_your_token_here

# AWS S3
AWS_ACCESS_KEY_ID=your-key
AWS_SECRET_ACCESS_KEY=your-secret
AWS_S3_BUCKET=applypro-pdfs
AWS_REGION=ap-south-1

# App
BACKEND_URL=http://localhost:8000
FRONTEND_URL=http://localhost:3000
```

---

## Verification Plan

### Automated Tests
```bash
# Backend
cd backend && pytest tests/ -v

# Frontend
cd frontend && npm run lint && npm run build
```

### Integration Tests
- Upload a sample PDF resume → score it against a sample JD → verify 5-category score
- Rewrite the same resume → verify before/after diff JSON
- Generate PDF → verify file downloads correctly
- Full auth flow: register → login → score → rewrite → view history

### Manual Verification
- Verify frontend design looks premium (dark theme, animations, responsive)
- Test on mobile viewport
- Verify Docker Compose builds and runs cleanly
