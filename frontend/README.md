# Internship Atlas

Internship tracking dashboard built with Vite, React, Tailwind CSS, and Lucide icons.

## Run locally

```bash
npm install
npm run dev
```

The dashboard loads the live `internships.json` feed first. If it is unavailable, Vite serves a local fallback from the repository-root `internships.json` file. Application statuses, notes, and applied dates are stored in this browser's `localStorage`.

## Resume matching

Open **Resume profile** to upload or replace a PDF, DOCX, TXT, or Markdown resume. Text is extracted in the browser and is never uploaded; only the latest filename, detected skills, and timestamp are saved in `localStorage`. Review the detected skills, add or remove keywords, then sort and filter internships by their local match scores. By default, listings are limited to India and sorted by resume match, highest first; use the location selector to choose another location or view remote roles.

## Trust screening

Each listing gets a transparent rule-based trust score from its application host, source, collector quality status, company and role details, and possible red-flag phrases or links. This is a triage aid, not a guarantee that a company or listing is genuine; use the company verification links in the detail drawer before applying.

The optional **Check with AI** action uses the separate Node backend in `backend/`. Set `VITE_VERIFY_API_URL` to that backend's base URL; the Gemini key belongs only in the backend's `GEMINI_API_KEY` environment variable.

Create a production build with `npm run build`.

The root `render.yaml` blueprint configures a free Render Static Site using `frontend/` as the build root and rewrites app routes to `index.html`.
