# Prenota Locale

MVP completo per la prenotazione di prodotti del commercio locale.

## Stack

- Backend: FastAPI, SQLAlchemy async, Alembic
- Database: PostgreSQL 16 + PostGIS
- Frontend: React 18, Vite, TypeScript, Tailwind CSS
- Pagamenti: Stripe Payment Intents
- Notifiche: Resend + FCM stub
- Mappe: Google Maps JavaScript API
- Storage: Supabase Storage

## Moduli chiusi

- `M0-M23` completati
- Backend: auth, profili, catalogo, richieste, pagamenti, notifiche, cron job, recensioni, dashboard stats
- Frontend: auth, home, ricerca, vetrina pubblica, prenotazione, dashboard cliente, console negoziante, mappe, grafici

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
3. Copiare `frontend/.env.example` in `frontend/.env`
3. Avviare Vite:

```bash
npm run dev
```

### Docker Compose

```bash
cp backend/.env.example backend/.env
docker-compose up --build
```

Servizi previsti:

- Backend: `http://localhost:8000`
- Frontend: `http://localhost:5173`
- Postgres/PostGIS: `localhost:5432`

## Smoke Test

Backend:

```bash
PYTHONPATH=.python_packages:backend python3 -m pytest backend/tests
```

Frontend:

```bash
cd frontend
npm run build
```

Stack locale:

```bash
docker-compose up --build -d
curl http://127.0.0.1:8000/health
docker-compose exec -T backend alembic current
```

## Deploy Checklist

Backend Railway:

- `DATABASE_URL`
- `ALEMBIC_DATABASE_URL`
- `JWT_SECRET_KEY`
- `STRIPE_SECRET_KEY`
- `STRIPE_WEBHOOK_SECRET`
- `RESEND_API_KEY`
- `FROM_EMAIL`
- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`
- `SUPABASE_STORAGE_BUCKET`
- `GOOGLE_MAPS_API_KEY`
- `FRONTEND_URL`
- `CORS_ORIGINS`

Frontend Vercel:

- `VITE_API_BASE_URL`
- `VITE_STRIPE_PUBLISHABLE_KEY`
- `VITE_GOOGLE_MAPS_API_KEY`

Infrastruttura esterna:

- Supabase: Postgres, PostGIS, Storage bucket immagini, chiavi anon/service-role
- Stripe: chiavi test/live, webhook verso `/api/v1/webhooks/stripe`
- Resend: dominio mittente verificato
- Google Maps: JavaScript API abilitata e restrizioni chiave configurate

Verifiche prima del deploy:

- `alembic upgrade head` su database target
- login utente e negoziante
- creazione prodotto con immagini
- creazione richiesta con deposito Stripe
- conferma/rifiuto negoziante
- ritiro con pickup code
- review post-ritiro
- dashboard cliente e negoziante
