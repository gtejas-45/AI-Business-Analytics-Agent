# Development Roadmap — InsightForge AI

## Completed Phases

### Modules 1–13: Core Backend, Data Engine, ML Engine & Multi-Agent System
- FastAPI + PostgreSQL + SQLAlchemy ORM (`datasets` and `analysis_history`)
- Data profiling, automated cleaning, EDA & Matplotlib/Seaborn visualization engine
- Semantic KPI engine and read-only SQL engine (`sqlglot` validated)
- Scikit-Learn task detection, preprocessing pipelines, model training, permutation explainability, and Isolation Forest anomaly detection
- LangGraph Multi-Agent Orchestrator (`supervisor`, `data_analyst`, `tool_calling`, `sql`, `ml_prediction`, `root_cause`, `visualization`, `decision_support`)

### Module 14: Frontend Workspace & Full Integration
- **14.8**: Professional AI Analyst result presentation (recommendations, risks, root cause cards, inline charts, execution & skip details, error handling)
- **14.9**: Analysis History page connected to PostgreSQL (`GET /api/history`, filters, detail expansion, delete)
- **14.10**: ML Predictions workbench (`Train & Compare`, `Live Prediction`, `Forecasting`, `Segmentation & Anomalies`)
- **14.11**: Visualizations page improvements (Interactive SVG Chart Explorer with tooltips, lightbox zoom, PNG download)
- **14.12**: Main Dashboard connected to live backend stats (`GET /api/dashboard/stats`) & recent activity
- **14.13**: Global loading states, dismissible alerts, live API & DB health indicator in Topbar
- **14.14**: End-to-end frontend-to-backend integration & verification

### Module 15: Automated Business Reports
- `backend/data_engine/report_generator.py`
- Export CSV, multi-sheet Excel (`.xlsx`), and multi-page Executive PDF reports with KPIs, AI insights, and charts

### Module 16: Advanced Agentic AI
- Smart column auto-detection from natural language questions (`auto_detect_columns`)
- Conversational follow-up history (`conversation_history`) across AI Analyst turns
- Clean human-readable Markdown formatting in `response_formatter.py`

### Module 17: Advanced Predictive Analytics
- `backend/ml_engine/advanced_ml.py`
- Multi-model comparison (`Linear/Logistic Regression`, `Random Forest`, `Gradient Boosting`)
- Real-time single-record prediction
- Time-series metric forecasting and K-Means segmentation

### Module 18: Testing & Quality Engineering
- `tests/test_api_integration.py` (9 isolated end-to-end API, ML, report, and SQL security tests)
- ESLint + Vite production build verification

### Module 19: Deployment & Production Readiness
- Configurable `CORS_ORIGINS` and structured logging in `backend/main.py`
- `/api/health` database connectivity endpoint
- `backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml`, `render.yaml`, `.env.example`, and `README.md`
