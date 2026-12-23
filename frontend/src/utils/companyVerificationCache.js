export const AI_VERIFICATION_STORAGE_KEY = "internship-atlas:company-verification:v1";
export const AI_VERIFICATION_CACHE_TTL_MS = 24 * 60 * 60 * 1000;

const AI_VERDICTS = new Set(["Genuine", "Caution", "Avoid", "Unknown"]);

export function normalizeCompanyName(company) {
  return String(company || "")
    .normalize("NFKC")
    .trim()
    .replace(/\s+/g, " ")
    .toLowerCase();
}

export function readCachedAiVerdicts() {
  try {
    const serialized = localStorage.getItem(AI_VERIFICATION_STORAGE_KEY);
    if (!serialized) return {};

    const cache = JSON.parse(serialized);
    if (!cache || typeof cache !== "object" || Array.isArray(cache)) return {};

    const now = Date.now();
    return Object.fromEntries(
      Object.entries(cache).flatMap(([companyKey, result]) => {
        if (!AI_VERDICTS.has(result?.verdict) || typeof result.checkedAt !== "string") {
          return [];
        }
        const checkedAt = Date.parse(result.checkedAt);
        const age = now - checkedAt;
        return Number.isFinite(checkedAt) && age >= 0 && age < AI_VERIFICATION_CACHE_TTL_MS
          ? [[normalizeCompanyName(companyKey), result.verdict]]
          : [];
      }),
    );
  } catch (error) {
    console.error("Could not read cached AI company verdicts:", error);
    return {};
  }
}
