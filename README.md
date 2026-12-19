# Ruta Segura — Alertas de Seguridad Vial y Urbana (Tipo Waze)

Aplicación web/PWA orientada a alertas de seguridad en tiempo real y zonas históricas de riesgo (hurto, raponazo, atraco, etc.), construida con **Vue 3 + PrimeVue (JavaScript)**, **Leaflet + OpenStreetMap**, **FastAPI (Python)**, **WebSockets** y **PostgreSQL + PostGIS**.

## Arquitectura

- **Frontend (`frontend/`)**: Vue 3 + Vite + PrimeVue 4 (JavaScript) + Pinia + Leaflet + PWA base con geofencing por GPS, alerta de voz (`SpeechSynthesis`) y vibración.
- **Backend (`backend/`)**: FastAPI (Python 3.12) + SQLAlchemy Async + GeoAlchemy2 + WebSockets en tiempo real + motor de puntaje de confianza y validación espacial.
- **Base de datos (`database/`)**: PostgreSQL 16 + PostGIS 3.4 con índices espaciales `GIST` para consultas en milisegundos (`ST_DWithin`).
- **Enrutamiento seguro**: Servicio preparado en `backend/app/services/routing_service.py` para integrarse con **OSRM** o **Valhalla**.

## Capas de riesgo

1. **Capa histórica (mapa de calor)**: Estadísticas agregadas (ej. Policía Nacional / Secretaría de Seguridad) filtrables por localidad, barrio, franja horaria, modalidad y tipo de transporte.
2. **Capa en vivo (pins temporales)**: Reportes comunitarios anónimos con vencimiento automático (1–2 horas), decaimiento de confianza y confirmación cruzada estilo Waze (*"¿Sigues viendo riesgo aquí? Sí / No"*).

## Requisitos

- Docker y Docker Compose (recomendado para PostGIS)
- Python 3.12+ (para correr backend local)
- Node.js 20+ y npm (para correr frontend local)

## Inicio rápido

### 1. Configurar variables de entorno
```bash
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

### 2. Levantar PostgreSQL + PostGIS con Docker
```bash
docker compose up -d db
```

### 3. Correr el Backend (FastAPI)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Documentación interactiva disponible en `http://localhost:8000/docs`.

### 4. Correr el Frontend (Vue 3 + PrimeVue)
```bash
cd frontend
npm install
npm run dev
```
Aplicación disponible en `http://localhost:5173`.

### O levantar todo el stack con Docker Compose
```bash
docker compose up --build
```
