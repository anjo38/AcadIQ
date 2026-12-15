# AI Agent for Academic Management System (Phase 1)

**Student:** Anjo Joyan (Register No. `MG24103A4872`)  
**Institution:** St. George's College Aruvithura — Dept. of Computer Applications (BCA)

## Implemented Architecture & AI Technologies
1. **Authentication (Login & Logout):**
   - JWT Bearer authentication (`POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`)
   - Server-side `revoked_tokens` table so logging out invalidates the session token immediately.
   - Role-based dashboards for **Student**, **Faculty**, and **Administrator**.
2. **Core Feature Completed End-to-End — Attendance Management + 75% Predictor + PDF Export:**
   - **Faculty:** Single-screen fast batch attendance marking (`Mark All Present` / individual toggles) saving directly to the database.
   - **Student:** Sub-20ms dashboard with subject-wise progress, exact **75% Attendance Predictor** (classes needed vs safe buffer), interactive **What-If Simulator**, date-wise logs, and **ReportLab PDF export**.
3. **Machine Learning & Deep Learning (`backend/app/ml_engine.py`):**
   - `RandomForestClassifier` for academic/attendance risk classification (`Low Risk`, `Moderate Risk`, `High Risk`).
   - `MLPRegressor` Deep Learning Neural Network (`32 -> 16` ReLU hidden layers) for projected final score & estimated SGPA.
4. **Vector Database (`backend/app/vector_store.py`):**
   - Local persistent dense semantic vector index (`TF-IDF + TruncatedSVD` cosine similarity saved to `vector_index.json`) indexing college 75% rules, condonation policies, study guides, and newly published faculty/admin announcements.
5. **Function-Calling AI Agent (`backend/app/agent.py`):**
   - Executes real SQL, ML/DL, and Vector DB tools, returns structured tables + PDF export actions, and optionally upgrades to **Gemini** or **OpenAI** when `GEMINI_API_KEY` or `OPENAI_API_KEY` is set in `backend/.env`.
6. **Database (`backend/schema.sql` & `backend/app/database.py`):**
   - Ready out-of-the-box with SQLite (`scga_ams.db`) and full MySQL 8+ DDL (`backend/schema.sql`) + `DATABASE_URL` support.

## Quick Start
Run both servers with:
```bash
./start_demo.sh
```
Or manually in two terminals:
```bash
# Terminal 1: FastAPI Backend
cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000

# Terminal 2: Vue.js Frontend
cd frontend && npm run dev
```

Open **http://localhost:5173** in your browser.

## Demo Credentials (5-Digit Admission Number = Password)
| Role | 5-Digit Admission No. | Password |
| :--- | :--- | :--- |
| **Student (Anjo Joyan)** | `24103` | `24103` |
| **Faculty (Prof. Arun Kurian)** | `10101` | `10101` |
| **Administrator** | `90001` | `90001` |
