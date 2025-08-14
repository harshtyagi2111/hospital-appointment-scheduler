# AstraSchedule – Agentic Appointment Scheduling (Inya.ai + FastAPI)

Production-ready starter for building an **autonomous appointment scheduling agent** with **Inya.ai** (no-code) and a lightweight **FastAPI** backend for availability, bookings, cancellations, and webhooks.

## What’s inside
- **/backend** – FastAPI app with SQLite, SQLAlchemy models, action webhooks for Inya.ai, unit tests, and a Postman collection.
- **/flows** – Intents/entities YAML and prompt scaffolding for agent reasoning.
- **/ops** – Docker + Compose to run locally.
- **/docs** – Architecture notes and a Concept Note PDF.

## Quickstart (local)
```bash
cd backend
python -m venv .venv && source .venv/bin/activate  # (Windows: .venv\Scripts\activate)
pip install -r requirements.txt
uvicorn app:app --reload --port 8000
# API docs: http://localhost:8000/docs
```

## Quickstart (Docker)
```bash
docker compose -f ../ops/docker-compose.yml up --build
# API docs: http://localhost:8000/docs
```

## Environment
Copy and edit:
```
cp backend/.env.example backend/.env
```
- `DATABASE_URL` – default is SQLite file `sqlite:///./app.db`
- `DEFAULT_BRANCH_ID` – default branch for tests
- `BOOKING_BUFFER_MIN` – cleanup/buffer minutes between slots

## Inya.ai Integration (no-code)
1. Create a new agent in **Inya.ai** (Scheduling).  
2. Define intents: `book`, `reschedule`, `cancel`, `availability`, `previsit`, `directions`.
3. Define entities (slots): `name`, `phone`, `patient_id`, `specialty`, `provider`, `branch`, `date`, `time`, `modality`, `insurance`, `notes`.
4. Add Actions (webhooks) pointing to your backend:
   - `POST /webhook/inya` (one endpoint that routes based on `action` field) or separate endpoints per action.
5. Map your dialog nodes to actions:
   - **Check availability** → calls backend to fetch open slots.
   - **Create booking** → calls backend to reserve.
   - **Cancel booking** → calls backend to cancel.
6. Publish to channels (Voice, WhatsApp, Web). Configure OTP verification and reminders in Inya’s flow OR via your CRM.

## Testing
- Use **Postman collection** in `/backend/postman_collection.json`.
- Run unit tests:
```bash
pytest -q
```

## Next steps
- Replace SQLite with Postgres; plug in your HIS/EMR or FSM APIs.
- Add WhatsApp/SMS reminders and a simple waitlist.
- Expand to multi-language prompts in `flows/sample_prompts.md`.
