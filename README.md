# Prenota Locale

Scaffolding iniziale dell'MVP per la prenotazione di prodotti del commercio locale.

## Stack

- Backend: FastAPI, SQLAlchemy async, Alembic
- Database: PostgreSQL 16 + PostGIS
- Frontend: React 18, Vite, TypeScript, Tailwind CSS

## Avvio locale

### Backend

1. Copiare `backend/.env.example` in `backend/.env`
2. Creare un virtualenv Python 3.12+
3. Installare le dipendenze con `pip install -r backend/requirements.txt`
4. Avviare il backend da `backend/` con:

```bash
uvicorn app.main:app --reload
```

Healthcheck:

```bash
curl http://localhost:8000/health
```

### Frontend

1. Entrare in `frontend/`
2. Installare le dipendenze con `npm install`
3. Avviare Vite:

```bash
npm run dev
```

### Docker Compose

```bash
cp backend/.env.example backend/.env
docker compose up --build
```

Servizi previsti:

- Backend: `http://localhost:8000`
- Frontend: `http://localhost:5173`
- Postgres/PostGIS: `localhost:5432`
