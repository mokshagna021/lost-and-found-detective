# The Lost & Found Detective

> **"Lost Something? Let AI Find It."**

An AI-powered, multi-agent campus Lost & Found investigation, matching, ownership verification, and handover recovery platform built with **React + TypeScript + Tailwind CSS**, **Python FastAPI**, **Google Gemini Multimodal AI**, and **SQLite / Firebase Firestore** persistence.

---

## Architecture Overview

### Multi-Agent System (7 Specialized Agents + Central Orchestrator)
1. **Vision Detective Agent** (`backend/app/agents/vision_detective.py`) — Analyzes uploaded item photographs via Google Gemini multimodal vision (`google-genai` SDK) or Pillow perceptual dHash + colour histograms in Demo Heuristic Mode.
2. **Description Analysis Agent** (`backend/app/agents/description_analysis.py`) — Extracts keywords, expands campus item synonyms (e.g., *wallet ↔ billfold ↔ cardholder*), flags conflicting descriptions, and generates semantic embeddings (`gemini-embedding-001`).
3. **Smart Matching Agent** (`backend/app/agents/smart_matching.py`) — Computes configurable weighted heuristic scores across 6 signals:
   - Visual similarity (`30%`)
   - Description similarity (`25%`)
   - Distinguishing features (`20%`)
   - Location compatibility (`10%`)
   - Time compatibility (`10%`)
   - Category compatibility (`5%`)
   - Includes safety guards so location/time alone or category alone never fabricate matches.
4. **Duplicate Detection Agent** (`backend/app/agents/duplicate_detection.py`) — Flags probable duplicate lost or found reports for administrator merge review without auto-deleting.
5. **Ownership Verification Agent** (`backend/app/agents/ownership_verification.py`) — Generates non-leading private questions from encrypted confidential clues, evaluates responses, never leaks answers, never uses biometric/facial recognition, and enforces `Manual Review Required` for high-risk items (Identity Cards, Wallets, Electronics, Jewellery).
6. **Notification Agent** (`backend/app/agents/notification_agent.py`) — Dispatches deduplicated in-app alerts for matches, verification requests/results, scheduled handovers, and completed recoveries.
7. **Recovery Coordination Agent** (`backend/app/agents/recovery_coordination.py`) — Suggests safe public campus handover points, manages the 6-stage pipeline (`REPORTED → MATCH FOUND → VERIFICATION PENDING → VERIFIED → HANDOVER SCHEDULED → RECOVERED`), requires dual confirmation (or admin approval), and handles disputes.
8. **Central Agent Orchestrator** (`backend/app/agents/orchestrator.py`) — Coordinates the 7-stage timeline, logs every agent step to `agent_logs`, and persists investigation dossiers.

---

## Technology Stack & Persistence Modes

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Lucide React, Recharts, React Router v7, Axios
- **Backend:** Python 3.13, FastAPI, Pydantic v2, PyJWT, Cryptography (Fernet), Pillow, `google-genai`
- **Database & Storage:**
  - **Default Local Mode (`DATABASE_BACKEND=sqlite`):** Runs immediately out of the box with zero cloud setup using persistent SQLite (`backend/data/detective.db`) + local disk upload storage (`backend/uploads/`) + PBKDF2-SHA256 + JWT auth.
  - **Firebase Mode (`DATABASE_BACKEND=firestore`):** Switchable via `.env` to Google Cloud Firestore + Firebase Cloud Storage using the included security rules and composite indexes in `firebase/`.
- **AI Mode:**
  - **Live Gemini AI:** Set `GEMINI_API_KEY` in `backend/.env` to activate live multimodal vision, structured JSON extraction, verification generation, and embeddings.
  - **Demo Heuristic Mode:** When `GEMINI_API_KEY` is omitted, the app runs deterministic Pillow + NLP heuristic analysis and clearly labels all outputs as `Demo Heuristic Mode`.

---

## Quickstart (Local Development)

### 1. Environment Setup
Copy `.env.example` to `backend/.env` (optional for default SQLite + Demo Heuristic mode):
```bash
cp .env.example backend/.env
```
To enable live Gemini AI, add your key to `backend/.env`:
```env
GEMINI_API_KEY=your_google_gemini_api_key
```

### 2. Backend Setup (FastAPI)
```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
- API Docs (Swagger UI): `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/api/health`

### 3. Frontend Setup (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
- Web Application: `http://localhost:5173`

---

## Demo Evaluator Accounts (Seeded Automatically)

| Role | Email | Password |
|---|---|---|
| Student / Item Owner | `student@campus.demo` | `Detective123!` |
| Finder | `finder@campus.demo` | `Detective123!` |
| Administrator | `admin@campus.demo` | `AdminDetective123!` |

*(One-click Demo Login buttons are also available on `/auth`.)*

---

## Running Automated Tests

```bash
cd backend
.venv\Scripts\python.exe -m pytest -v
```

Frontend typecheck & production build:
```bash
cd frontend
npm run build
```

---

## API Reference Summary

- **Auth:** `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/forgot-password`, `POST /api/auth/reset-password`, `GET /api/auth/me`, `POST /api/auth/logout`
- **Lost Items:** `POST /api/lost-items`, `GET /api/lost-items`, `GET /api/lost-items/{id}`, `PATCH /api/lost-items/{id}`, `POST /api/lost-items/{id}/close`
- **Found Items:** `POST /api/found-items`, `GET /api/found-items`, `GET /api/found-items/{id}`, `PATCH /api/found-items/{id}`
- **AI & Investigation:** `GET /api/ai/status`, `POST /api/ai/uploads`, `GET /api/ai/investigations`, `GET /api/ai/investigations/{report_id}`, `POST /api/ai/investigations/{report_id}/run`, `GET /api/ai/public-showcase`
- **Matches:** `GET /api/matches`, `GET /api/matches/{match_id}`, `POST /api/matches/{match_id}/action`
- **Verification:** `GET /api/verification`, `POST /api/verification/start/{match_id}`, `GET /api/verification/{id}`, `POST /api/verification/{id}/submit`, `POST /api/verification/{id}/admin-decision`
- **Notifications:** `GET /api/notifications`, `POST /api/notifications/{id}/read`, `POST /api/notifications/read-all`
- **Recovery:** `GET /api/recovery`, `POST /api/recovery/schedule`, `POST /api/recovery/{id}/confirm`, `POST /api/recovery/{id}/dispute`, `POST /api/recovery/{id}/resolve`
- **Admin:** `GET /api/admin/dashboard-summary`, `GET /api/admin/analytics`, `GET /api/admin/users`, `PATCH /api/admin/users/{id}`, `GET /api/admin/agent-logs`, `GET /api/admin/duplicates`, `POST /api/admin/flags`, `GET /api/admin/flags`, `POST /api/admin/flags/{id}/moderate`, `GET /api/admin/export`

---

## Deployment Guide

1. **Backend (Cloud Run / Render / Railway):**
   - Build from `backend/`, start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Configure `APP_SECRET_KEY`, `CORS_ORIGINS`, `GEMINI_API_KEY`, and optionally `DATABASE_BACKEND=firestore`, `FIREBASE_PROJECT_ID`, `FIREBASE_SERVICE_ACCOUNT_PATH`, `FIREBASE_STORAGE_BUCKET`.
   - Deploy Firebase rules & indexes from `firebase/`: `firebase deploy --only firestore:rules,firestore:indexes,storage`
2. **Frontend (Firebase Hosting / Vercel):**
   - Set `VITE_API_BASE_URL=https://<your-backend-domain>/api`
   - Run `npm run build` and deploy `frontend/dist/`.
