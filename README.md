# Truck Weather Routing

A React and Django app that helps a truck driver choose the safest route. It compares three
routes, checks the forecast for the hour the truck reaches each checkpoint, applies the load
rules, and explains its recommendation in one line.

**Live app:** https://trucks.brandselevates.online

**Live API:** https://truck-routing.blackgrass-a69f2c29.westus3.azurecontainerapps.io/docs/

## Run it locally

You need Python 3.12+ and Node 22+. No API keys are needed.

**Backend** (http://localhost:8000)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export DJANGO_DEBUG=true         # Windows PowerShell: $env:DJANGO_DEBUG="true"
python manage.py runserver
```

**Frontend** (http://localhost:5173)

```bash
cd frontend
npm install
npm run dev
```

## Tests

```bash
cd backend && python manage.py test                     # needs DJANGO_DEBUG=true
cd frontend && npm test && npm run lint && npm run build
```

The backend tests cover every risk threshold and load rule, the ranking order, checkpoint
spacing and ETAs, the detour logic, forecast hours, and the API with its error cases. They do
not touch the network.

## How it works

```
React + MUI + Leaflet                    Django REST Framework
┌───────────────────┐  GET /api/places/        ┌───────────────┐   Open-Meteo geocoding
│ TripForm          │ ───────────────────────► │ clients/      │ ► Nominatim
│ RouteCard, list   │  POST /api/routes/plan/  │ route_options │ ► OSRM
│ TripMap, slider   │ ◄─────────────────────── │ trip, risk,   │ ► Open-Meteo forecast
└───────────────────┘  one response, 48 h      │ recommendation│
                                               └───────────────┘
```

| File | Job |
| --- | --- |
| `backend/planner/risk.py` | Thresholds and load rules |
| `backend/planner/recommendation.py` | Ranking and the one-line reason |
| `backend/planner/route_options.py` | Finding three different routes |
| `backend/planner/trip.py` | Puts a plan together: checkpoints, ETAs, weather, totals |
| `backend/planner/clients/` | One module per outside service |
| `frontend/src/map/heatLayer.ts` | The weather band and its animation |
| `frontend/src/theme.ts` | Material UI theme |

### API

The backend serves an interactive API page at `/docs/`, where both endpoints can be tried.

`POST /api/routes/plan/`

```json
{
  "origin": { "name": "Cheyenne, Wyoming", "lat": 41.13998, "lon": -104.82025 },
  "destination": "Billings, MT",
  "departure": "2026-12-31T08:00",
  "load": 45000,
  "interval": 25
}
```

A place can be a name, or a name with coordinates. A departure without a time zone means local
time at the origin. Errors always have a readable `detail`, and form errors also have `fields`.

| Status | Meaning |
| --- | --- |
| 400 | A field is wrong, or a place was not found |
| 422 | No road connects the two places |
| 503 | A routing, geocoding or weather service failed |

### Services

| Service | Used for | Cached for |
| --- | --- | --- |
| [OSRM demo server](https://project-osrm.org) | Routes, and travel time at every point | 6 hours |
| [Open-Meteo forecast](https://open-meteo.com) | Hourly wind, rain, snow and time zone | 30 minutes |
| [Open-Meteo geocoding](https://open-meteo.com/en/docs/geocoding-api) | City suggestions while typing | 7 days |
| [Nominatim](https://nominatim.org) | Addresses typed without picking a suggestion | 7 days |

Nominatim's usage policy does not allow autocomplete, so suggestions come from Open-Meteo.

### Three routes

OSRM is asked for alternatives first. On long trips it often has only one or two. The missing
ones are found by routing through a point to the side of the fastest route, 12% to 30% of the
trip distance away. A detour is kept only if it shares less than 80% of its road with the other
routes and takes at most 40% longer. When a side point causes an out-and-back trip off the
highway, that stretch is cut. If no good third route exists, the app shows two and says so.

### Weather and risk

1. A checkpoint is placed every 10, 25 or 50 miles, and at the destination.
2. Its ETA is the departure plus OSRM's driving time to that exact point.
3. The forecast is read for the hour that contains the ETA. Open-Meteo gives rain and snow as the
   total for the *previous* hour, so those values are shifted by one hour.
4. Wind, rain and snow are classified separately and the worst one wins. The load rules can raise
   the wind level.

| | Low | Moderate | High | Severe | No Travel |
| --- | --- | --- | --- | --- | --- |
| Wind, mph | < 25 | 25 to < 35 | 35 to < 45 | 45 to < 55 | ≥ 55 |
| Rain, in/hr | < 0.10 | 0.10 to < 0.25 | 0.25 to < 0.50 | 0.50 to 1.00 | > 1.00 |
| Snow, in/hr | < 0.5 | 0.5 to < 1.0 | 1.0 to < 2.0 | 2.0 to 3.0 | > 3.0 |

- Wind 45 to 54 mph with more than 30,000 lb is No Travel.
- Wind 35 to 44 mph with more than 40,000 lb is Severe.

A checkpoint speaks for the road nearest to it, which is half the way to each neighbour. Those
lengths give the miles at each level. The average risk is weighted by them, from 0 (Low) to 4
(No Travel).

### Recommendation

Routes are compared on No Travel miles, then Severe miles, High miles, average risk, and travel
time. The next figure only counts when the ones before it are equal. No Travel miles are not in
the brief's list, but a road that must not be driven has to rank below a Severe one. If even the
best route has No Travel miles, the app says not to leave.

### Heatmap

The plan includes 49 hourly values for each checkpoint, so the slider never calls the server.
Each value is a decimal: the whole part is the risk level and the fraction shows how close the
weather is to the next one. The band blends between checkpoints and between hours.

The routes are cut into at most about 600 pieces on one canvas. Moving the slider only changes
the colour of the pieces that differ, outside React's rendering.

The band shows the forecast at the slider time. The dots keep the risk on arrival, because that
is what the totals and the recommendation are based on. A truck marker connects the two: it shows
where the driver is at the slider time. The play button runs through all 48 hours.

### Made for drivers

The answer comes first, drawn as a highway sign, with the road numbers a driver looks for. Fields
and buttons are at least 44 pixels high, so they work with a thumb or a glove. Every risk colour
has its name next to it. On a phone the order is answer, map, slider, details. Animations are off
for people who ask their device for reduced motion.

## Decisions and limits

- **Car travel times.** The OSRM demo server has no truck profile, so bridge heights, weight
  limits and truck speeds are not checked. `clients/osrm.py` is the only file to change for a
  truck routing service.
- **No rest breaks.** ETAs assume continuous driving. Hours-of-service stops would move later
  ETAs on trips above 11 hours.
- **Sustained wind.** The rules say "wind", so gusts are not used.
- **Strict order.** As the brief asks, a tiny difference in average risk beats a shorter time.
  Averages are compared at the two decimals shown on screen.
- **Forecast grid.** Checkpoints within about 3 miles share a forecast, which keeps requests low.
- **Memory cache.** It is per process, so the server runs one process with eight threads. Redis
  would be the next step before running more than one.
- **US places only**, and departures up to 10 days ahead.
- **Sample trip.** If a live service is down, the app offers a real plan saved on 30 December
  2026. It is clearly labelled as sample data and never appears by itself.

## Deploy

The live app runs the Docker image on **Azure Container Apps** and the frontend on **Cloudflare
Workers**:

```bash
# Backend. Set DJANGO_SECRET_KEY, DJANGO_ALLOWED_HOSTS and CORS_ALLOWED_ORIGINS on the app.
az acr build -r <registry> -t truck-routing:v1 backend
az containerapp update -g <group> -n <app> --image <registry>.azurecr.io/truck-routing:v1

# Frontend
cd frontend
VITE_API_URL=https://<backend address> npm run build
npx wrangler deploy --name <worker> --assets dist --compatibility-date 2026-12-01
```

It also runs on free plans:

**Backend on Render**: choose New, then Blueprint, and pick this repository. `render.yaml` sets up
the Docker service. Enter your frontend address for `CORS_ALLOWED_ORIGINS`.

**Frontend on Vercel**: import the repository, set the root directory to `frontend`, and add
`VITE_API_URL` with the backend address (no slash at the end).

If you deploy the backend first, set `CORS_ALLOWED_ORIGINS` once Vercel has given you the address.
Render's free servers sleep when idle, so the first request can take up to a minute.
