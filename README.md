# RETAIL RECOVER AI

RETAIL RECOVER AI is a retail complaint-to-recovery system for capturing customer complaints, understanding their causes and business impact, recommending recovery actions, routing work to the right people, and tracking resolution and customer satisfaction.

The project is being built as a **modular monolith**: one application with clear internal boundaries, rather than a collection of independently deployed services.

## Technology stack

- **Frontend:** React and Vite
- **Backend:** Python and FastAPI
- **Database:** MySQL 8.4, accessed through SQLAlchemy and PyMySQL
- **Machine learning:** scikit-learn and XGBoost
- **NLP:** Hugging Face Transformers and Sentence Transformers
- **Generative AI:** Gemini API through the `google-genai` SDK
- **Retrieval-augmented generation:** FAISS and Sentence Transformers
- **Charts:** Recharts
- **Authentication:** JWT and secure password hashing

MySQL is the project database. PostgreSQL, MongoDB, and SQLite are not part of this project.

## Project layout

```text
frontend/          React + Vite user interface
backend/           FastAPI modular monolith and local backend environment template
  app/
    models/        SQLAlchemy database models
    schemas/       API request and response schemas
    routes/        HTTP endpoints
    services/      Application and business services
    ml/            Model inference and ML integration
    ai/            Gemini and language-model integrations
    workflows/     Complaint, approval, and resolution workflows
    rules/         Routing, recovery, SLA, and escalation rules
    utilities/     Shared backend helpers
ml_training/       Model training scripts, notebooks, and data workspace
knowledge_base/    Source documents for retrieval and recovery guidance
docs/              Project and implementation documentation
.github/           Repository-level Copilot instructions
```

## Secrets and local configuration

Keep credentials and API keys out of source control. Copy `backend/.env.example` to `backend/.env` for local development and provide secrets through environment variables. The `.env` file is ignored by Git; do not commit it.

`JWT_SECRET_KEY` is required and must be a private, randomly generated signing key. Do not reuse the example placeholder in a deployed environment.

## Backend authentication

Apply database changes with Alembic from the `backend` directory:

```powershell
.\.venv\Scripts\alembic.exe upgrade head
```

Authentication endpoints:

- `POST /api/v1/auth/register` creates a customer account; public registration cannot assign roles.
- `POST /api/v1/auth/login` returns a short-lived bearer token.
- `GET /api/v1/auth/me` returns the authenticated account.

Send the token as `Authorization: Bearer <token>`. Customers can create complaints and read only their own complaint/order records. Support agents and department managers can access and manage complaint and order records and view customer records. Admins have staff access and can create, update, and delete customer records. Customer accounts cannot access staff-only routes or update complaints/orders.

Run the backend tests from `backend` with `.\.venv\Scripts\python.exe -m pytest -q`.

## Current status

The backend includes MySQL-backed complaint, customer, and order APIs, with JWT authentication and role-based access control.
