# Smart Crop Advisor

A production-oriented full-stack crop recommendation system combining a Random Forest agronomy model, Indian mandi-market viability scoring, and visual plant-disease screening. The frontend is a responsive farmer dashboard with live weather auto-fill, photo upload, nutrient-gap visualization, and downloadable advisory reports.

## Project structure

```text
smart-crop-advisor/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── ml_engine.py
│   │   ├── disease_service.py
│   │   ├── market_service.py
│   │   ├── weather_service.py
│   │   └── schemas.py
│   ├── models/
│   ├── data/
│   ├── train.py
│   ├── Dockerfile
│   ├── Procfile
│   ├── runtime.txt
│   ├── start.sh
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── app.js
│   ├── config.js
│   ├── translations.js
│   └── styles.css
├── render.yaml
└── README.md
```

## How the recommendation works

1. The Random Forest pipeline predicts agronomy suitability from N, P, K, temperature, humidity, pH, and rainfall.
2. `predict_proba()` supplies the top three crops.
3. Each crop receives a market viability score from demand stability, mandi price, and profit margin.
4. Final Smart Score = 70% agronomy + 30% market viability.
5. Soil advice compares current NPK/pH against the ideal crop profile.

## Plant disease screening

The `/api/disease/analyze` endpoint accepts a JPEG, PNG, or WebP leaf photo up to
8 MB. It extracts green coverage, discoloration, lesion, and texture features,
then returns a diagnosis, confidence, severity, treatment, and prevention guidance.
The interface supports camera capture, drag-and-drop upload, and a photo preview.

The result is a visual screening aid and explicitly notes that laboratory
confirmation is required for critical treatment decisions.

## Setup

Use Python 3.10 or newer. The requirements automatically select compatible NumPy,
pandas, and scikit-learn releases for Python 3.14+.

```powershell
cd "C:\Users\subha\crop ml\smart-crop-advisor\backend"
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python train.py
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`. OpenAPI documentation is at `http://127.0.0.1:8000/docs`.

To enable live OpenWeatherMap data, create `backend/.env`:

```env
OPENWEATHER_API_KEY=your_api_key
```

Without a key, `/api/weather` returns realistic regional seasonal defaults.

## Launch frontend

In a second terminal:

```powershell
cd "C:\Users\subha\crop ml\smart-crop-advisor\frontend"
python -m http.server 5500
```

Open `http://127.0.0.1:5500`.

## Mobile use

The dashboard has touch-sized controls, compact NPK cards, a sticky mobile
header, safe-area support for modern phones, and a fixed bottom "Analyze My
Farm" action. The plant photo control uses the phone camera when available.

## Regional languages

The language selector includes English and all 22 scheduled Indian languages:
Assamese, Bengali, Bodo, Dogri, Gujarati, Hindi, Kannada, Kashmiri, Konkani,
Maithili, Malayalam, Manipuri, Marathi, Nepali, Odia, Punjabi, Sanskrit,
Santali, Sindhi, Tamil, Telugu, and Urdu.

The selected language is saved in the browser and applied to the core dashboard,
farm, weather, disease scan, navigation, and result labels.

## Render deployment

The repository includes a Render Blueprint (`render.yaml`), Dockerfile,
Procfile, runtime declaration, start script, and environment template.

1. Push the repository to GitHub.
2. In Render, choose **Blueprint** and connect this repository.
3. Render reads `render.yaml`, creates `smart-crop-advisor-api`, installs
   `backend/requirements.txt`, and starts the FastAPI server.
4. Set `OPENWEATHER_API_KEY` in the Render dashboard if live weather is needed.
5. Copy the generated Render URL and update
   `frontend/config.js` if the service name differs from the live URL,
   `https://smart-crop-advisor-api-dtcp.onrender.com`.
6. Commit and push the frontend update so GitHub Pages uses the hosted API.

The Render service exposes `GET /api/health` for health checks and is configured
to allow the GitHub Pages origin.

## API examples

Health:

```powershell
curl http://127.0.0.1:8000/api/health
```

Weather:

```powershell
curl "http://127.0.0.1:8000/api/weather?city=Kolkata"
```

Recommendation:

```powershell
curl -X POST http://127.0.0.1:8000/api/recommend -H "Content-Type: application/json" -d '{\"N\":90,\"P\":45,\"K\":40,\"ph\":6.3,\"temperature\":26,\"humidity\":82,\"rainfall\":220,\"region\":\"West Bengal\",\"land_area_acres\":2}'
```

Disease photo:

```powershell
curl -X POST http://127.0.0.1:8000/api/disease/analyze -F "image=@plant-leaf.jpg" -F "crop=Rice"
```
