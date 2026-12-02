# Copilot instructions

## Project objective

Build RETAIL RECOVER AI, an end-to-end retail complaint management system that:

1. Captures complaints from customers.
2. Analyzes category, sentiment, severity, and business risk.
3. Recommends suitable recovery actions such as refunds, replacements, or coupons.
4. Assigns complaints to the appropriate department and employee.
5. Manages approvals, service-level agreements (SLAs), and escalations.
6. Tracks resolution, customer feedback, and satisfaction.
7. Identifies recurring complaint causes.
8. Provides management dashboards and business insights.

## Technology stack

- Frontend: React and Vite.
- Backend: Python and FastAPI.
- Database: MySQL 8.4, SQLAlchemy ORM, and the PyMySQL driver.
- Machine learning: scikit-learn and XGBoost.
- NLP: Hugging Face Transformers and Sentence Transformers.
- Generative AI: Gemini API using the `google-genai` SDK.
- RAG: FAISS and Sentence Transformers.
- Charts: Recharts.
- Authentication: JWT and secure password hashing.

Use **MySQL**, not PostgreSQL. Do not use MongoDB or SQLite.

## Architecture principles

- Keep the backend a modular monolith with clear internal boundaries; do not introduce microservices without explicit approval.
- Keep HTTP routes thin. Put business behavior in services, and keep persistence, schemas, workflows, rules, ML, and AI integrations in their respective backend modules.
- Keep the React frontend organized around reusable UI and clear feature boundaries.
- Keep integrations behind focused modules so providers and implementation details do not leak across the application.
- Prefer straightforward, beginner-friendly designs over unnecessary abstractions.

## Coding and safety rules

- Never place passwords, API keys, tokens, or other secrets in source code. Read secrets from environment variables; use the ignored `backend/.env` for local backend configuration and keep `.env.example` free of real credentials.
- Validate external input and use explicit types and clear error handling.
- Hash passwords with a suitable password-hashing library; never store or log plaintext passwords.
- Add focused tests for new behavior and run the relevant checks when changing code.
- Follow existing naming, formatting, and project patterns. Keep changes scoped to the requested feature.
- Do not install dependencies or generate application code unless the task calls for it.
- Document meaningful setup or behavior changes in the relevant documentation.
