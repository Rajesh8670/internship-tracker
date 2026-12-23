# Company Verification API

Optional Node.js API for the dashboard's on-demand Gemini company check. The Gemini key stays on the backend and is never sent to the browser.

## Run locally

```powershell
cd backend
npm install
$env:GEMINI_API_KEY = "your-gemini-api-key"
$env:GEMINI_MODEL = "gemini-3.5-flash-lite" # optional; this is the default
$env:ENABLE_SEARCH_GROUNDING = "true" # optional; defaults to true
$env:FRONTEND_ORIGIN = "http://localhost:5173"
npm start
```

The API listens on port `3001` by default. Check `GET http://localhost:3001/api/health`, then set `VITE_VERIFY_API_URL=http://localhost:3001` in `frontend/.env.local` and restart Vite. Without that frontend variable, the dashboard keeps AI checking disabled and shows a setup hint.

`POST /api/verify-company` accepts `{ "company": "Example Inc", "role": "Software Intern", "url": "https://example.com/jobs/1" }`. The backend uses `GEMINI_MODEL` (default `gemini-3.5-flash-lite`) with Google Search grounding enabled by default. If a grounded request hits a quota or grounding error, it retries once without search grounding and returns `grounded: false`, caps confidence at Medium, and notes the lack of live search in the summary. Set `ENABLE_SEARCH_GROUNDING=false` to disable grounding without making the initial grounded request. Successful checks are cached for 24 hours per normalized company name, and uncached checks are rate-limited per client. Gemini API error messages are included in backend logs and error responses to aid diagnosis.

## Render Web Service

The root `render.yaml` includes the optional Node Web Service and sets `GEMINI_MODEL` to `gemini-3.5-flash-lite` and `ENABLE_SEARCH_GROUNDING` to `true`. Sync the blueprint, set `GEMINI_API_KEY` in the Render Dashboard when prompted, and deploy. You can change the model or disable grounding by overriding `GEMINI_MODEL` or setting `ENABLE_SEARCH_GROUNDING=false` in the backend service environment. The frontend's `VITE_VERIFY_API_URL` and backend's `FRONTEND_ORIGIN` are connected to the Render service URLs by the blueprint. Keep the key only in the backend environment; never add it to frontend variables or source control.
