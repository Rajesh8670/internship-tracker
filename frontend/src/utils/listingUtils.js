export function getListingKey(listing) {
  return (
    listing.record_key ||
    listing.recordKey ||
    listing["Record Key"] ||
    listing.application_url ||
    listing.url ||
    `${listing.company || "company"}:${listing.title || "role"}:${listing.location || ""}`
  );
}

export function isDataset(payload) {
  return (
    payload !== null &&
    typeof payload === "object" &&
    Array.isArray(payload.internships)
  );
}

export function formatDate(value) {
  if (!value) return "Date not listed";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat("en", {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(date);
}

export function displayValue(value) {
  if (value === null || value === undefined || value === "") return "Not specified";
  if (Array.isArray(value)) return value.length ? value.join(", ") : "Not specified";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

export function readableLabel(key) {
  return key
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export function descriptionAsText(value) {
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

export function getSourceColor(source = "") {
  const lower = source.toLowerCase();
  if (lower.includes("linkedin")) return "source-blue";
  if (lower.includes("naukri")) return "source-violet";
  if (lower.includes("internshala")) return "source-orange";
  if (lower.includes("greenhouse")) return "source-emerald";
  if (lower.includes("lever")) return "source-cyan";
  return "source-slate";
}

export function compareNewest(left, right) {
  const leftDate = Date.parse(left.posted_date || "");
  const rightDate = Date.parse(right.posted_date || "");
  const leftValid = Number.isFinite(leftDate);
  const rightValid = Number.isFinite(rightDate);
  if (leftValid !== rightValid) return leftValid ? -1 : 1;
  return leftValid ? rightDate - leftDate : 0;
}

export function getQueueQualificationReason(matchDetails, trustResult, aiVerdict) {
  const reasons = [];
  if (aiVerdict === "Genuine") reasons.push("AI Verified: Genuine");
  if (matchDetails) {
    reasons.push(`${matchDetails.score}% Match`);
    if (matchDetails.matchedSkills.length) {
      reasons.push(`${matchDetails.matchedSkills.length} matched skills`);
    }
  }
  reasons.push(`${trustResult.tier} Trust`);
  return reasons.join(" · ");
}
