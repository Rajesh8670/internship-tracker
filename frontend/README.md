# Internship Atlas

Internship tracking dashboard built with Vite, React, Tailwind CSS, and Lucide icons.

## Run locally

```bash
npm install
npm run dev
```

The dashboard loads the live `internships.json` feed first. If it is unavailable, Vite serves a local fallback from the repository-root `internships.json` file. Application statuses, notes, and applied dates are stored in this browser's `localStorage`.

## Resume matching

Open **Resume profile** to upload or replace a PDF, DOCX, TXT, or Markdown resume. Text is extracted in the browser and is never uploaded; only the latest filename, detected skills, and timestamp are saved in `localStorage`. Review the detected skills, add or remove keywords, then sort and filter internships by their local match scores.

Create a production build with `npm run build`.

The root `render.yaml` blueprint configures a free Render Static Site using `frontend/` as the build root and rewrites app routes to `index.html`.
