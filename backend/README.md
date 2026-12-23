# Company Verification API

Optional Node.js API for the dashboard's on-demand Gemini company check. The Gemini key stays on the backend and is never sent to the browser.

## Run locally

```powershell
cd backend
npm install
$env:GEMINI_API_KEY = "your-gemini-api-key"
$env:FRONTEND_ORIGIN = "http://localhost:5173"
npm start
```

The API listens on port `3001` by default. Check `GET http://localhost:3001/api/health`, then set `VITE_VERIFY_API_URL=http://localhost:3001` in `frontend/.env.local` and restart Vite. Without that frontend variable, the dashboard keeps AI checking disabled and shows a setup hint.

`POST /api/verify-company` accepts `{ "company": "Example Inc", "role": "Software Intern", "url": "https://example.com/jobs/1" }`. The backend uses Gemini 2.5 Flash with Google Search grounding, caches successful checks for 24 hours per normalized company name, and rate-limits uncached checks per client.

## Render Web Service

The root `render.yaml` includes the optional Node Web Service. Sync the blueprint, set `GEMINI_API_KEY` in the Render Dashboard when prompted, and deploy. The frontend's `VITE_VERIFY_API_URL` and backend's `FRONTEND_ORIGIN` are connected to the Render service URLs by the blueprint. Keep the key only in the backend environment; never add it to frontend variables or source control.
