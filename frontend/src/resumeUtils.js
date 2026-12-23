import pdfWorkerUrl from "pdfjs-dist/build/pdf.worker.min.mjs?url";

const PARSE_TIMEOUT_MS = 30_000;

export const SKILL_DICTIONARY = [
  { name: "Python", category: "Languages", aliases: [] },
  { name: "JavaScript", category: "Languages", aliases: ["JS", "ECMAScript"] },
  { name: "TypeScript", category: "Languages", aliases: ["TS"] },
  { name: "Java", category: "Languages", aliases: [] },
  { name: "C++", category: "Languages", aliases: [] },
  { name: "C#", category: "Languages", aliases: [] },
  { name: "Ruby", category: "Languages", aliases: [] },
  { name: "PHP", category: "Languages", aliases: [] },
  { name: "Kotlin", category: "Languages", aliases: [] },
  { name: "Swift", category: "Languages", aliases: [] },
  { name: "Rust", category: "Languages", aliases: [] },
  { name: "SQL", category: "Languages", aliases: [] },
  { name: "Bash", category: "Languages", aliases: ["Shell scripting"] },
  { name: "HTML", category: "Web", aliases: ["HTML5"] },
  { name: "CSS", category: "Web", aliases: ["CSS3"] },
  { name: "React", category: "Frameworks", aliases: ["React.js"] },
  { name: "Next.js", category: "Frameworks", aliases: ["NextJS"] },
  { name: "Angular", category: "Frameworks", aliases: ["Angular.js"] },
  { name: "Vue.js", category: "Frameworks", aliases: ["Vue", "VueJS"] },
  { name: "Node.js", category: "Frameworks", aliases: ["Node", "NodeJS"] },
  { name: "Express", category: "Frameworks", aliases: ["Express.js"] },
  { name: "Tailwind CSS", category: "Frameworks", aliases: ["Tailwind"] },
  { name: "FastAPI", category: "Frameworks", aliases: [] },
  { name: "Django", category: "Frameworks", aliases: [] },
  { name: "Flask", category: "Frameworks", aliases: [] },
  { name: "Spring Boot", category: "Frameworks", aliases: [] },
  { name: ".NET", category: "Frameworks", aliases: ["Dotnet"] },
  { name: "PostgreSQL", category: "Databases", aliases: ["Postgres"] },
  { name: "MySQL", category: "Databases", aliases: [] },
  { name: "MongoDB", category: "Databases", aliases: ["Mongo"] },
  { name: "Redis", category: "Databases", aliases: [] },
  { name: "SQLite", category: "Databases", aliases: [] },
  { name: "DynamoDB", category: "Databases", aliases: [] },
  { name: "Cassandra", category: "Databases", aliases: [] },
  { name: "Docker", category: "Tools", aliases: [] },
  { name: "Kubernetes", category: "Tools", aliases: ["K8s"] },
  { name: "Git", category: "Tools", aliases: [] },
  { name: "GitHub", category: "Tools", aliases: [] },
  { name: "AWS", category: "Tools", aliases: ["Amazon Web Services"] },
  { name: "Azure", category: "Tools", aliases: ["Microsoft Azure"] },
  { name: "Google Cloud", category: "Tools", aliases: ["GCP"] },
  { name: "Terraform", category: "Tools", aliases: [] },
  { name: "Linux", category: "Tools", aliases: [] },
  { name: "CI/CD", category: "Tools", aliases: ["Continuous integration", "Continuous delivery"] },
  { name: "Postman", category: "Tools", aliases: [] },
  { name: "Kafka", category: "Tools", aliases: ["Apache Kafka"] },
  { name: "REST API", category: "Concepts", aliases: ["RESTful API", "REST APIs"] },
  { name: "GraphQL", category: "Concepts", aliases: [] },
  { name: "System Design", category: "Concepts", aliases: [] },
  {
    name: "DSA",
    category: "Concepts",
    aliases: ["Data Structures and Algorithms", "Data Structures & Algorithms"],
  },
  { name: "Machine Learning", category: "Concepts", aliases: ["ML"] },
  { name: "Deep Learning", category: "Concepts", aliases: [] },
  { name: "Data Science", category: "Concepts", aliases: [] },
  { name: "NLP", category: "Concepts", aliases: ["Natural Language Processing"] },
  { name: "Generative AI", category: "Concepts", aliases: ["GenAI"] },
  { name: "Microservices", category: "Concepts", aliases: [] },
  { name: "OOP", category: "Concepts", aliases: ["Object-Oriented Programming"] },
];

const KNOWN_SKILLS = new Map(
  SKILL_DICTIONARY.flatMap((entry) =>
    [entry.name, ...entry.aliases].map((term) => [term.toLowerCase(), entry]),
  ),
);

function escapeRegExp(value) {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function containsKeyword(text, keyword) {
  const pattern = new RegExp(
    `(^|[^a-z0-9])${escapeRegExp(keyword.trim())}(?![a-z0-9])`,
    "i",
  );
  return pattern.test(text);
}

function normalizeText(value) {
  return String(value || "")
    .replace(/<[^>]*>/g, " ")
    .replace(/&nbsp;/gi, " ")
    .replace(/&amp;/gi, "&")
    .replace(/&lt;/gi, "<")
    .replace(/&gt;/gi, ">")
    .replace(/&quot;/gi, '"')
    .replace(/&#39;/gi, "'")
    .replace(/\s+/g, " ")
    .trim();
}

function flattenValue(value) {
  if (value === null || value === undefined) return "";
  if (Array.isArray(value)) return value.map(flattenValue).join(" ");
  if (typeof value === "object") return Object.values(value).map(flattenValue).join(" ");
  return String(value);
}

function listingSearchText(listing) {
  return normalizeText(
    [
      listing.title,
      listing.description_snippet,
      listing.required_skills,
      listing.skills,
      listing.tags,
      listing.requirements,
      listing.keywords,
      listing.job_description,
    ]
      .map(flattenValue)
      .join(" "),
  );
}

export function canonicalizeSkill(value) {
  const trimmed = String(value || "").trim();
  return KNOWN_SKILLS.get(trimmed.toLowerCase())?.name || trimmed;
}

export function getSkillCategory(value) {
  return KNOWN_SKILLS.get(String(value || "").trim().toLowerCase())?.category || "Custom";
}

export function detectResumeSkills(text) {
  const source = String(text || "");
  return SKILL_DICTIONARY.filter((entry) =>
    [entry.name, ...entry.aliases].some((term) => containsKeyword(source, term)),
  ).map((entry) => entry.name);
}

function readTextFile(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === "string") resolve(reader.result);
      else reject(new Error("The selected text file could not be read."));
    };
    reader.onerror = () => reject(reader.error || new Error("The selected file could not be read."));
    reader.readAsText(file);
  });
}

function withTimeout(promise, message, onTimeout) {
  let timeoutId;
  const timeout = new Promise((_, reject) => {
    timeoutId = setTimeout(() => {
      try {
        onTimeout?.();
      } catch (error) {
        console.warn("Could not cancel timed-out resume parsing:", error);
      }
      reject(new Error(message));
    }, PARSE_TIMEOUT_MS);
  });
  return Promise.race([promise, timeout]).finally(() => clearTimeout(timeoutId));
}

async function extractPdfPages(document) {
  const pages = [];
  for (let pageNumber = 1; pageNumber <= document.numPages; pageNumber += 1) {
    const page = await document.getPage(pageNumber);
    const content = await page.getTextContent();
    pages.push(content.items.map((item) => ("str" in item ? item.str : "")).join(" "));
  }
  return pages.join("\n");
}

export async function extractResumeText(file) {
  const extension = file.name.split(".").pop()?.toLowerCase();
  let text;

  if (extension === "txt" || extension === "md") {
    text = await readTextFile(file);
  } else if (extension === "docx") {
    try {
      const { default: mammoth } = await import("mammoth");
      const result = await withTimeout(
        file.arrayBuffer().then((arrayBuffer) => mammoth.extractRawText({ arrayBuffer })),
        "DOCX parsing timed out after 30 seconds. Try a smaller or re-saved DOCX file.",
      );
      text = result.value;
    } catch (error) {
      const detail = error instanceof Error ? error.message : "Unknown DOCX parsing error";
      if (detail.includes("timed out")) throw error;
      throw new Error(`Could not parse this DOCX (${detail}). Try re-saving it as a standard DOCX file.`);
    }
  } else if (extension === "pdf") {
    let document;
    let destroyPromise;
    const destroyDocument = () => {
      if (!destroyPromise && document) destroyPromise = document.destroy();
      return destroyPromise || Promise.resolve();
    };
    try {
      const pdfjsLib = await import("pdfjs-dist");
      pdfjsLib.GlobalWorkerOptions.workerSrc = pdfWorkerUrl;
      const data = await withTimeout(
        file.arrayBuffer(),
        "Reading this PDF timed out after 30 seconds. Try a smaller or OCR-processed copy.",
      );
      const loadingTask = pdfjsLib.getDocument({
        data: new Uint8Array(data),
      });
      document = await withTimeout(
        loadingTask.promise,
        "PDF parsing timed out after 30 seconds. Scanned/image-only PDFs need OCR before upload.",
        () => {
          void loadingTask
            .destroy()
            .catch((error) => console.warn("Could not stop timed-out PDF loading:", error));
        },
      );
      text = await withTimeout(
        extractPdfPages(document),
        "PDF text extraction timed out after 30 seconds. Try a smaller PDF or an OCR-processed copy.",
        () => {
          void destroyDocument().catch((error) =>
            console.warn("Could not stop timed-out PDF text extraction:", error),
          );
        },
      );
    } catch (error) {
      const detail = error instanceof Error ? error.message : "Unknown PDF parsing error";
      if (detail.includes("timed out")) throw error;
      throw new Error(
        `Could not parse this PDF (${detail}). If it is scanned or image-only, run OCR and try again.`,
      );
    } finally {
      await destroyDocument().catch((error) =>
        console.warn("Could not finish PDF parser cleanup:", error),
      );
    }
  } else {
    throw new Error("Choose a PDF, DOCX, TXT, or Markdown resume.");
  }

  const normalized = normalizeText(text);
  if (!normalized && extension === "pdf") {
    throw new Error(
      "No searchable text was found in this PDF. It may be scanned or image-only; run OCR before uploading it.",
    );
  }
  if (!normalized) {
    throw new Error(`No readable text was found in this ${extension.toUpperCase()} resume.`);
  }
  return normalized;
}

export function scoreListingMatch(listing, resumeSkills) {
  const skills = [...new Set((resumeSkills || []).map(canonicalizeSkill).filter(Boolean))];
  if (!skills.length) {
    return { score: 0, matchedSkills: [], missingSkills: [] };
  }

  const listingText = listingSearchText(listing);
  const matchedSkills = skills.filter((skill) => containsKeyword(listingText, skill));
  const missingSkills = skills.filter((skill) => !matchedSkills.includes(skill));
  const matchedTechnicalSkill = matchedSkills.some((skill) =>
    KNOWN_SKILLS.has(skill.toLowerCase()),
  );
  const title = String(listing.title || "");
  const roleAlignment = /\b(software|backend|back-end|full[- ]?stack|frontend|front-end|sde|web developer|developer|engineer|machine learning|data science|devops|cloud|qa|security)\b/i.test(
    title,
  );
  const internship = /\bintern(ship)?\b/i.test(title);
  const nonTechnicalDomain = /\b(sales|marketing|human resources|recruit(?:er|ing|ment)|finance|accounting|business development)\b/i.test(
    title,
  );

  let score = Math.round((matchedSkills.length / skills.length) * 80);
  if (roleAlignment) score += 15;
  if (internship) score += 5;
  if (nonTechnicalDomain && !matchedTechnicalSkill) score -= 20;

  return {
    score: Math.max(0, Math.min(100, score)),
    matchedSkills,
    missingSkills,
  };
}
