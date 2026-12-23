import { useEffect, useRef, useState } from "react";
import { ExternalLink, RefreshCw, Sparkles } from "lucide-react";
import {
  AI_VERIFICATION_CACHE_TTL_MS,
  AI_VERIFICATION_STORAGE_KEY,
  normalizeCompanyName,
} from "../utils/companyVerificationCache.js";

const API_BASE_URL = String(import.meta.env.VITE_VERIFY_API_URL || "")
  .trim()
  .replace(/\/+$/, "");
const VERDICTS = ["Genuine", "Caution", "Avoid", "Unknown"];
const CONFIDENCE_LEVELS = ["High", "Medium", "Low"];

function safeSourceUrl(value) {
  if (typeof value !== "string") return "";
  try {
    const url = new URL(value);
    return url.protocol === "https:" || url.protocol === "http:" ? url.href : "";
  } catch {
    return "";
  }
}

function normalizeResult(value) {
  if (
    !value ||
    !VERDICTS.includes(value.verdict) ||
    !CONFIDENCE_LEVELS.includes(value.confidence) ||
    typeof value.summary !== "string" ||
    !value.summary.trim() ||
    !Array.isArray(value.pros) ||
    !value.pros.every((item) => typeof item === "string") ||
    !Array.isArray(value.redFlags) ||
    !value.redFlags.every((item) => typeof item === "string") ||
    !Array.isArray(value.sources) ||
    typeof value.checkedAt !== "string"
  ) {
    throw new Error("The verification service returned an unexpected response.");
  }

  return {
    verdict: value.verdict,
    confidence: value.confidence,
    summary: value.summary,
    pros: value.pros,
    redFlags: value.redFlags,
    sources: value.sources
      .filter(
        (source) =>
          source &&
          typeof source.title === "string" &&
          typeof source.url === "string" &&
          safeSourceUrl(source.url),
      )
      .map((source) => ({ title: source.title, url: safeSourceUrl(source.url) })),
    checkedAt: value.checkedAt,
  };
}

function readCachedResult(companyKey) {
  if (!companyKey) return null;
  try {
    const serialized = localStorage.getItem(AI_VERIFICATION_STORAGE_KEY);
    if (!serialized) return null;
    const cache = JSON.parse(serialized);
    if (
      !cache ||
      typeof cache !== "object" ||
      Array.isArray(cache) ||
      !Object.prototype.hasOwnProperty.call(cache, companyKey)
    ) {
      return null;
    }
    const result = normalizeResult(cache[companyKey]);
    const checkedAt = Date.parse(result.checkedAt);
    const age = Date.now() - checkedAt;
    return Number.isFinite(checkedAt) && age >= 0 && age < AI_VERIFICATION_CACHE_TTL_MS
      ? result
      : null;
  } catch (error) {
    console.error("Could not read cached company verification:", error);
    return null;
  }
}

function saveCachedResult(companyKey, result) {
  try {
    const existing = JSON.parse(localStorage.getItem(AI_VERIFICATION_STORAGE_KEY) || "{}");
    const cache =
      existing && typeof existing === "object" && !Array.isArray(existing) ? existing : {};
    cache[companyKey] = result;
    localStorage.setItem(AI_VERIFICATION_STORAGE_KEY, JSON.stringify(cache));
  } catch (error) {
    console.error("Could not save company verification:", error);
  }
}

function formatCheckedAt(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "recently";
  return new Intl.DateTimeFormat("en", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

export default function CompanyAiVerification({
  company,
  role,
  url,
  onVerificationChange,
}) {
  const companyKey = normalizeCompanyName(company);
  const [resultState, setResultState] = useState(() => ({
    companyKey,
    result: readCachedResult(companyKey),
  }));
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const requestController = useRef(null);
  const result = resultState.companyKey === companyKey ? resultState.result : null;
  const configured = Boolean(API_BASE_URL);
  const canCheck = configured && Boolean(companyKey);

  useEffect(() => {
    if (requestController.current) {
      requestController.current.abort();
      requestController.current = null;
    }
    setResultState({ companyKey, result: readCachedResult(companyKey) });
    setError("");
    setLoading(false);
    return () => {
      if (requestController.current) {
        requestController.current.abort();
        requestController.current = null;
      }
    };
  }, [companyKey]);

  async function runCheck(forceRefresh = false) {
    if (!canCheck || loading) return;
    if (!forceRefresh && result) return;

    setLoading(true);
    setError("");
    const controller = new AbortController();
    requestController.current = controller;
    const timeoutId = window.setTimeout(() => controller.abort(), 45_000);

    try {
      const headers = { "Content-Type": "application/json" };
      if (forceRefresh) headers["X-Force-Refresh"] = "true";
      const response = await fetch(`${API_BASE_URL}/api/verify-company`, {
        method: "POST",
        headers,
        signal: controller.signal,
        body: JSON.stringify({ company, role, url }),
      });
      const payload = await response.json().catch(() => null);
      if (!response.ok) {
        throw new Error(
          typeof payload?.error === "string"
            ? payload.error
            : `Company verification failed (HTTP ${response.status}).`,
        );
      }

      const nextResult = normalizeResult(payload);
      setResultState({ companyKey, result: nextResult });
      saveCachedResult(companyKey, nextResult);
      onVerificationChange?.(companyKey, nextResult.verdict);
    } catch (requestError) {
      if (requestController.current !== controller) return;
      setError(
        controller.signal.aborted
          ? "The AI company check timed out. Please try again."
          : requestError.message || "Could not complete the AI company check.",
      );
    } finally {
      window.clearTimeout(timeoutId);
      if (requestController.current === controller) {
        requestController.current = null;
        setLoading(false);
      }
    }
  }

  return (
    <div className="ai-company-check">
      <div className="ai-check-toolbar">
        {!result ? (
          <button
            className="ai-check-button"
            type="button"
            disabled={!canCheck || loading}
            onClick={() => runCheck()}
          >
            {loading ? <RefreshCw className="ai-check-spinner" size={14} /> : <Sparkles size={14} />}
            {loading ? "Checking with AI…" : "Check with AI"}
          </button>
        ) : (
          <button
            className="ai-recheck-link"
            type="button"
            disabled={!canCheck || loading}
            onClick={() => runCheck(true)}
          >
            <RefreshCw className={loading ? "ai-check-spinner" : ""} size={12} />
            {loading ? "Checking again…" : "Re-check"}
          </button>
        )}
        {!configured && <span className="ai-check-hint">AI check endpoint not configured yet.</span>}
        {configured && !companyKey && (
          <span className="ai-check-hint">A company name is needed to run this check.</span>
        )}
      </div>

      {error && (
        <p className="ai-check-error" role="alert">
          {error}
        </p>
      )}

      {result && (
        <div className="ai-check-result" aria-live="polite">
          <div className="ai-check-result-heading">
            <span className={`ai-verdict-badge ai-verdict-${result.verdict.toLowerCase()}`}>
              {result.verdict}
            </span>
            <span className="ai-check-confidence">{result.confidence} confidence</span>
          </div>
          <p className="ai-check-summary">{result.summary}</p>

          {result.pros.length > 0 && (
            <div className="ai-check-list ai-check-pros">
              <strong>Positive signals</strong>
              <ul>
                {result.pros.map((item, index) => <li key={`${item}-${index}`}>{item}</li>)}
              </ul>
            </div>
          )}
          {result.redFlags.length > 0 && (
            <div className="ai-check-list ai-check-red-flags">
              <strong>Red flags</strong>
              <ul>
                {result.redFlags.map((item, index) => <li key={`${item}-${index}`}>{item}</li>)}
              </ul>
            </div>
          )}

          <div className="ai-check-sources">
            <strong>Google Search sources</strong>
            {result.sources.length ? (
              <ul>
                {result.sources.map((source) => (
                  <li key={source.url}>
                    <a href={source.url} target="_blank" rel="noopener noreferrer">
                      {source.title} <ExternalLink size={11} />
                    </a>
                  </li>
                ))}
              </ul>
            ) : (
              <p>No source links were returned by Google Search.</p>
            )}
          </div>
          <small className="ai-check-timestamp">Checked {formatCheckedAt(result.checkedAt)}</small>
        </div>
      )}
    </div>
  );
}
