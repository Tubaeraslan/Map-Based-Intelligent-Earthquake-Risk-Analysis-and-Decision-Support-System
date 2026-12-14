# Deprem Atlası Frontend

React, TypeScript, Vite ve React-Leaflet arayüzü. Mahalle ve OSM katmanları FastAPI'den yüklenir; API isteği başarısız olduğunda örnek veri gösterilmez.

## Local Development

1. Start PostGIS and import the project datasets from the repository root using the root README setup steps.
2. Start FastAPI from the repository root:

   ```bash
   source .venv/bin/activate
   uvicorn app.main:app --reload --app-dir backend
   ```

   The API is documented at `http://127.0.0.1:8000/docs`.
3. From `frontend/`, install dependencies and start Vite:

   ```bash
   npm install
   cp .env.example .env.local
   npm run dev
   ```

Vite proxies `/api/*` and `/health` to `http://127.0.0.1:8000` by default. Override `VITE_BACKEND_PROXY_TARGET` in `.env.local` if FastAPI uses another address. `VITE_API_BASE_URL` can be set for a direct API origin; direct cross-origin use must also be permitted by the backend's `CORS_ORIGINS` configuration.

## Connected API

- `GET /health`
- `GET /api/v1/neighborhoods?district=Kadıköy|Üsküdar`
- `GET /api/v1/neighborhoods/{neighborhood_id}`
- `GET /api/v1/layers/buildings?bbox=west,south,east,north&limit=1000`
- `GET /api/v1/layers/facilities?bbox=west,south,east,north&facility_type=hospital|fire_station&limit=1000`
- `GET /api/v1/layers/roads?bbox=west,south,east,north&limit=1000`

OSM endpoints use the implemented `/layers/` route and EPSG:4326 viewport bounds. The user can toggle each OSM layer; returned features and truncation metadata are displayed without substituting mock features. The neighborhood API provides source metrics and a separately attributed 2019 scenario; it does not provide a verified composite risk score, which the UI therefore does not calculate.

## Checks

```bash
npm run build
npm run lint
```
