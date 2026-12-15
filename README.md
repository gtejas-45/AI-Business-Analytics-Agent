# InsightForge AI — Autonomous Multi-Agent Business Analytics Platform

InsightForge AI is an end-to-end **Data Analytics, Machine Learning, and Multi-Agent AI** web application built with **FastAPI**, **LangGraph**, **Scikit-Learn**, **PostgreSQL**, and **React (Vite + Tailwind CSS)**.

It lets business users upload any CSV or Excel dataset and automatically perform data profiling, cleaning, exploratory data analysis (EDA), KPI calculation, interactive visualizations, predictive ML modeling, time-series forecasting, customer segmentation, anomaly detection, multi-agent root-cause & decision support analysis, and automated PDF/Excel/CSV report exports.

---

## Key Features

- **Data Engineering Pipeline**: Upload CSV/XLS/XLSX files, auto-profile schema & quality score, clean missing values/duplicates, and store metadata in PostgreSQL.
- **KPI Dashboard**: Semantic column detection (Sales, Profit, Cost, Salary, Date, etc.) with customizable role mapping and business KPI computation.
- **Interactive Visualizations & EDA**: Interactive SVG chart explorer (Bar, Line, Scatter, Distribution with tooltips) + Python Matplotlib/Seaborn statistical charts with lightbox zoom & PNG download.
- **Multi-Agent AI Business Analyst (LangGraph)**:
  - Supervisor routing with automatic column detection from natural-language questions and conversational follow-up context.
  - Specialist agents: Data Analyst, Tool Calling, Read-Only SQL Agent, Root Cause Agent, ML Prediction Agent, Visualization Agent, and Decision Support Agent.
- **Predictive ML Workbench (Scikit-Learn)**:
  - Auto task detection (`Regression` vs `Classification`) with model comparison (`Linear/Logistic Regression`, `Random Forest`, `Gradient Boosting`).
  - Permutation feature importance explainability and real-time single-record prediction.
  - Time-series metric forecasting, K-Means segmentation, and Isolation Forest anomaly detection.
- **Automated Business Reports**: Export multi-page Executive **PDF** reports (with KPIs, AI insights, and charts), multi-sheet **Excel (.xlsx)** workbooks, and **CSV** files.
- **Analysis History & Live Dashboard**: Real PostgreSQL statistics, recent activity feed, and searchable/filterable history of all AI conversations and ML runs.

---

## Tech Stack

- **Backend**: Python 3.11+, FastAPI, SQLAlchemy, PostgreSQL (`psycopg`), LangGraph, LangChain-Groq, Scikit-Learn, Pandas, NumPy, Matplotlib, Seaborn, OpenPyXL, SQLGlot
- **Frontend**: React 19, Vite, Tailwind CSS v4, Axios, React Router, Lucide Icons
- **Testing & Deployment**: Pytest, FastAPI TestClient, ESLint, Docker / Docker Compose, Render & Vercel ready

---

## Local Setup

### 1. Configure Environment
Copy `.env.example` to `.env` in the project root and set your PostgreSQL URL and Groq API key:
```bash
cp .env.example .env
```

### 2. Run Backend (FastAPI)
```bash
pip install -r requirements.txt
uvicorn backend.main:app --reload
```
API docs will be available at `http://127.0.0.1:8000/docs`.

### 3. Run Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## Running Tests & Linting

### Backend Integration Tests
```bash
pytest tests/test_api_integration.py -v
```
*(Uses an isolated in-memory SQLite test override so your PostgreSQL data stays untouched.)*

### Frontend Lint & Production Build
```bash
cd frontend
npm run lint
npm run build
```

---

## Deployment Guide

1. **Database**: Provision a managed PostgreSQL database (e.g., Neon, Supabase, or Render PostgreSQL) and copy its connection string into `DATABASE_URL`.
2. **Backend (Render / Railway / Docker)**:
   - Use `render.yaml` or `backend/Dockerfile`.
   - Set environment variables: `DATABASE_URL`, `GROQ_API_KEY`, `CORS_ORIGINS=https://your-frontend-domain.vercel.app`.
   - Health check endpoint: `GET /api/health`.
3. **Frontend (Vercel / Netlify / Docker)**:
   - Set `VITE_API_BASE_URL=https://your-backend-domain.onrender.com` and build `frontend/` (`npm run build`, output `dist/`).
4. **Full Local Container Stack**:
   ```bash
   docker-compose up --build
   ```
