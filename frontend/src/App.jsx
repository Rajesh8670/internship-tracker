import { useEffect, useMemo, useState } from "react";
import {
  ArrowUpRight,
  Bookmark,
  BriefcaseBusiness,
  Building2,
  CalendarDays,
  Check,
  ChevronDown,
  CircleCheck,
  Clock3,
  ExternalLink,
  FileText,
  MapPin,
  RefreshCw,
  Search,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  X,
} from "lucide-react";
import ResumeProfile from "./ResumeProfile.jsx";
import AssistedApplyActions from "./components/AssistedApplyActions.jsx";
import CompanyAiVerification from "./components/CompanyAiVerification.jsx";
import { scoreListingMatch } from "./resumeUtils.js";
import {
  isEligibleForApplyQueue,
  scoreTrust,
} from "./utils/trustUtils.js";
import {
  AI_VERIFICATION_STORAGE_KEY,
  normalizeCompanyName,
  readCachedAiVerdicts,
} from "./utils/companyVerificationCache.js";

const DATA_URL =
  "https://raw.githubusercontent.com/Rajesh8670/internship-tracker/main/internships.json";
const STATUS_OPTIONS = ["Not Applied", "Saved", "Applied", "Interview", "Rejected"];
const STORAGE_KEY = "internship-atlas:listings:v1";
const RESUME_STORAGE_KEY = "internship-atlas:resume:v1";
const SOURCE_GROUPS = [
  { label: "LinkedIn", match: /linkedin/i, color: "blue" },
  { label: "Naukri", match: /naukri/i, color: "violet" },
  { label: "Internshala", match: /internshala/i, color: "orange" },
  { label: "Greenhouse / Lever", match: /greenhouse|lever/i, color: "emerald" },
];

const STATUS_STYLES = {
  "Not Applied": "bg-slate-100 text-slate-600",
  Saved: "bg-amber-50 text-amber-700",
  Applied: "bg-blue-50 text-blue-700",
  Interview: "bg-violet-50 text-violet-700",
  Rejected: "bg-rose-50 text-rose-700",
};

function getListingKey(listing) {
  return (
    listing.record_key ||
    listing.recordKey ||
    listing["Record Key"] ||
    listing.application_url ||
    listing.url ||
    `${listing.company || "company"}:${listing.title || "role"}:${listing.location || ""}`
  );
}

function readSavedStates() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
    return saved && typeof saved === "object" && !Array.isArray(saved) ? saved : {};
  } catch (error) {
    console.error("Could not read saved internship statuses:", error);
    return {};
  }
}

function readResumeProfile() {
  try {
    const saved = JSON.parse(localStorage.getItem(RESUME_STORAGE_KEY) || "null");
    if (
      !saved ||
      typeof saved.filename !== "string" ||
      !Array.isArray(saved.skills) ||
      typeof saved.uploadedAt !== "string"
    ) {
      return null;
    }
    return {
      filename: saved.filename,
      skills: saved.skills.filter((skill) => typeof skill === "string"),
      uploadedAt: saved.uploadedAt,
    };
  } catch (error) {
    console.error("Could not read the saved resume profile:", error);
    return null;
  }
}

function isDataset(payload) {
  return (
    payload !== null &&
    typeof payload === "object" &&
    Array.isArray(payload.internships)
  );
}

function formatDate(value) {
  if (!value) return "Date not listed";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat("en", {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(date);
}

function displayValue(value) {
  if (value === null || value === undefined || value === "") return "Not specified";
  if (Array.isArray(value)) return value.length ? value.join(", ") : "Not specified";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function readableLabel(key) {
  return key
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function descriptionAsText(value) {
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

function getSourceColor(source = "") {
  const lower = source.toLowerCase();
  if (lower.includes("linkedin")) return "source-blue";
  if (lower.includes("naukri")) return "source-violet";
  if (lower.includes("internshala")) return "source-orange";
  if (lower.includes("greenhouse")) return "source-emerald";
  if (lower.includes("lever")) return "source-cyan";
  return "source-slate";
}

function StatCard({ label, value, icon: Icon, tone, detail }) {
  return (
    <div className="stat-card">
      <div className={`stat-icon ${tone}`}>
        <Icon size={18} strokeWidth={2.1} />
      </div>
      <div className="min-w-0">
        <p className="stat-label">{label}</p>
        <div className="flex items-end gap-2">
          <p className="stat-value">{value.toLocaleString()}</p>
          {detail && <span className="stat-detail">{detail}</span>}
        </div>
      </div>
    </div>
  );
}

function SourceBadge({ source }) {
  return (
    <span className={`source-badge ${getSourceColor(source)}`}>
      <span className="source-dot" />
      {source || "Other"}
    </span>
  );
}

function StatusBadge({ status }) {
  return (
    <span className={`status-badge ${STATUS_STYLES[status] || STATUS_STYLES["Not Applied"]}`}>
      {status}
    </span>
  );
}

function compareNewest(left, right) {
  const leftDate = Date.parse(left.posted_date || "");
  const rightDate = Date.parse(right.posted_date || "");
  const leftValid = Number.isFinite(leftDate);
  const rightValid = Number.isFinite(rightDate);
  if (leftValid !== rightValid) return leftValid ? -1 : 1;
  return leftValid ? rightDate - leftDate : 0;
}

function MatchBadge({ score }) {
  const tone = score >= 70 ? "match-high" : score >= 40 ? "match-medium" : "match-low";
  return (
    <span className={`match-badge ${tone}`} aria-label={`${score}% resume match`}>
      {score}% match
    </span>
  );
}

function TrustBadge({ trustResult }) {
  const label = trustResult.tier === "High" ? "High Trust" : `${trustResult.tier} Trust`;
  return (
    <span
      className={`trust-badge trust-${trustResult.tier.toLowerCase()}`}
      title={`Trust score: ${trustResult.score}/100`}
      aria-label={`${label}, ${trustResult.score} out of 100`}
    >
      {trustResult.tier === "Caution" ? "Caution" : label}
    </span>
  );
}

function getQueueQualificationReason(matchDetails, trustResult, aiVerdict) {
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

function ListingCard({
  listing,
  status,
  matchDetails,
  trustResult,
  queueMode,
  qualificationReason,
  onOpen,
  onStatusChange,
}) {
  const remote =
    /remote/i.test(listing.work_mode || "") || /remote/i.test(listing.location || "");

  function toggleStatus(nextStatus) {
    onStatusChange(status === nextStatus ? "Not Applied" : nextStatus);
  }

  return (
    <article className="listing-card">
      <button className="listing-card-main" type="button" onClick={onOpen}>
        <div className="flex items-start justify-between gap-3">
          <SourceBadge source={listing.source_platform} />
          <div className="listing-card-badges">
            {matchDetails && <MatchBadge score={matchDetails.score} />}
            <TrustBadge trustResult={trustResult} />
            <span
              className={`quality-badge ${
                listing.quality_status === "Review" ? "quality-review" : "quality-verified"
              }`}
            >
              {listing.quality_status === "Review" ? "Review" : "Verified"}
            </span>
          </div>
        </div>

        <div className="mt-4">
          <h3 className="listing-title">{listing.title || "Untitled opportunity"}</h3>
          <div className="listing-company-location">
            <p className="listing-company">
              <Building2 size={15} />
              {listing.company || "Company not listed"}
            </p>
            <span className="listing-location">
              <MapPin size={14} />
              {listing.location || "Location not specified"}
              {remote && listing.location && !/remote/i.test(listing.location) && (
                <span className="remote-tag">Remote</span>
              )}
            </span>
          </div>
        </div>

        <div className="listing-meta">
          <span>
            <CalendarDays size={15} />
            {formatDate(listing.posted_date)}
          </span>
        </div>

        {queueMode && (
          <div className="queue-qualification">
            <span>Why it qualifies</span>
            <p>{qualificationReason}</p>
          </div>
        )}

        <div className="flex items-center justify-between gap-3 border-t border-slate-100 pt-3">
          <StatusBadge status={status} />
          <span className="card-open-hint">
            Details <ArrowUpRight size={14} />
          </span>
        </div>
      </button>

      <div className={`card-actions ${queueMode ? "card-actions-queue" : ""}`}>
        {queueMode ? (
          <AssistedApplyActions
            listing={listing}
            status={status}
            matchedSkills={matchDetails?.matchedSkills || []}
            onStatusChange={onStatusChange}
            variant="card"
          />
        ) : (
          <>
            <button
              className={`quick-action ${status === "Applied" ? "quick-action-active" : ""}`}
              type="button"
              onClick={() => toggleStatus("Applied")}
              aria-label="Toggle applied status"
              aria-pressed={status === "Applied"}
            >
              <Check size={14} />
              Applied
            </button>
            <button
              className={`quick-action ${status === "Saved" ? "quick-action-saved" : ""}`}
              type="button"
              onClick={() => toggleStatus("Saved")}
              aria-label="Toggle saved status"
              aria-pressed={status === "Saved"}
            >
              <Bookmark size={14} />
              Save
            </button>
            <button
              className={`quick-action quick-action-reject ${
                status === "Rejected" ? "quick-action-rejected" : ""
              }`}
              type="button"
              onClick={() => toggleStatus("Rejected")}
              aria-label="Toggle rejected status"
              aria-pressed={status === "Rejected"}
            >
              <X size={14} />
              Reject
            </button>
            <button
              className={`quick-action ${status === "Interview" ? "quick-action-interview" : ""}`}
              type="button"
              onClick={() => toggleStatus("Interview")}
              aria-label="Toggle interview status"
              aria-pressed={status === "Interview"}
            >
              <CalendarDays size={14} />
              Interview
            </button>
          </>
        )}
        <label className="card-status-select">
          <span className="sr-only">Application status</span>
          <select
            value={status}
            onChange={(event) => onStatusChange(event.target.value)}
            aria-label={`Change status for ${listing.title || "this opportunity"}`}
          >
            {STATUS_OPTIONS.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
          <ChevronDown size={14} />
        </label>
      </div>
    </article>
  );
}

function DetailDrawer({
  listing,
  status,
  savedState,
  matchDetails,
  trustResult,
  onAiVerificationChange,
  onClose,
  onStatusChange,
  onNotesChange,
}) {
  useEffect(() => {
    const onKeyDown = (event) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  const entries = Object.entries(listing).filter(([key]) => key !== "description_snippet");
  const description = descriptionAsText(listing.description_snippet);

  return (
    <div className="drawer-backdrop" onMouseDown={onClose}>
      <aside
        className="detail-drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby="drawer-title"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <div className="drawer-topbar">
          <span className="drawer-kicker">
            <FileText size={15} />
            Opportunity details
          </span>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Close details">
            <X size={19} />
          </button>
        </div>

        <div className="drawer-scroll">
          <div className="drawer-heading">
            <SourceBadge source={listing.source_platform} />
            <h2 id="drawer-title">{listing.title || "Untitled opportunity"}</h2>
            <p>
              <Building2 size={17} />
              {listing.company || "Company not listed"}
            </p>
            <div className="flex flex-wrap gap-2">
              <StatusBadge status={status} />
              <span
                className={`quality-badge ${
                  listing.quality_status === "Review" ? "quality-review" : "quality-verified"
                }`}
              >
                {listing.quality_status === "Review" ? "Review" : "Verified listing"}
              </span>
            </div>
          </div>

          {matchDetails && (
            <section className="drawer-section match-analysis" aria-labelledby="match-analysis-title">
              <div className="match-analysis-heading">
                <h3 id="match-analysis-title">Resume match</h3>
                <MatchBadge score={matchDetails.score} />
              </div>
              <div className="match-skill-group">
                <span className="match-skill-label">Matched skills</span>
                {matchDetails.matchedSkills.length ? (
                  <div className="match-skill-chips">
                    {matchDetails.matchedSkills.map((skill) => (
                      <span className="match-skill-chip match-skill-found" key={skill}>
                        {skill}
                      </span>
                    ))}
                  </div>
                ) : (
                  <p className="match-empty-copy">
                    No tracked resume skills or keywords were found in this listing.
                  </p>
                )}
              </div>
              <div className="match-skill-group">
                <span className="match-skill-label">Missing skills / keywords</span>
                {matchDetails.missingSkills.length ? (
                  <div className="match-skill-chips">
                    {matchDetails.missingSkills.map((skill) => (
                      <span className="match-skill-chip match-skill-missing" key={skill}>
                        {skill}
                      </span>
                    ))}
                  </div>
                ) : (
                  <p className="match-empty-copy">
                    {matchDetails.matchedSkills.length
                      ? "All tracked resume skills appear in this listing."
                      : "Add skills to your resume profile to see keyword overlap."}
                  </p>
                )}
              </div>
            </section>
          )}

          <section className="drawer-section trust-breakdown" aria-labelledby="trust-breakdown-title">
            <div className="trust-breakdown-heading">
              <div>
                <h3 id="trust-breakdown-title">Trust &amp; Genuineness Breakdown</h3>
                <p>{trustResult.score}/100 based on listing signals</p>
              </div>
              <TrustBadge trustResult={trustResult} />
            </div>
            <div className="trust-signals">
              {trustResult.signals.length ? (
                trustResult.signals.map((signal, index) => (
                  <div className={`trust-signal trust-signal-${signal.type}`} key={`${signal.label}-${index}`}>
                    <CircleCheck size={15} />
                    <span>{signal.label}</span>
                  </div>
                ))
              ) : (
                <p className="trust-no-signals">No additional trust signals were detected.</p>
              )}
            </div>
            <div className="company-verification">
              <span>Verify this company</span>
              <div>
                <a
                  href={`https://www.google.com/search?q=${encodeURIComponent(`${listing.company || ""} glassdoor reviews`)}`}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Glassdoor Reviews <ExternalLink size={13} />
                </a>
                <a
                  href={`https://www.google.com/search?q=${encodeURIComponent(`${listing.company || ""} ambitionbox reviews`)}`}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  AmbitionBox <ExternalLink size={13} />
                </a>
                <a
                  href={`https://www.linkedin.com/search/results/companies/?keywords=${encodeURIComponent(listing.company || "")}`}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  LinkedIn Company <ExternalLink size={13} />
                </a>
              </div>
            </div>
            <CompanyAiVerification
              company={listing.company || ""}
              role={listing.title || ""}
              url={
                listing.application_url ||
                listing.applicationUrl ||
                listing.url ||
                listing.job_url ||
                listing.jobUrl ||
                listing.applyUrl ||
                listing.link ||
                ""
              }
              onVerificationChange={onAiVerificationChange}
            />
          </section>

          <div className="drawer-section">
            <div className="section-heading">
              <h3>Track this opportunity</h3>
              {status === "Applied" && savedState.appliedDate && (
                <span className="applied-date">
                  <CalendarDays size={13} /> Applied {formatDate(savedState.appliedDate)}
                </span>
              )}
            </div>
            <label className="field-label" htmlFor="status-select">
              Application status
            </label>
            <div className="select-wrap">
              <select
                id="status-select"
                value={status}
                onChange={(event) => onStatusChange(event.target.value)}
              >
                {STATUS_OPTIONS.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
              <ChevronDown size={16} />
            </div>
            <button
              className="reset-status-button"
              type="button"
              onClick={() => onStatusChange("Not Applied")}
            >
              Reset to Not Applied
            </button>
            <label className="field-label mt-4" htmlFor="notes">
              Personal notes
            </label>
            <textarea
              id="notes"
              className="notes-field"
              rows={4}
              placeholder="Add a reminder, referral name, or follow-up note..."
              value={savedState.notes || ""}
              onChange={(event) => onNotesChange(event.target.value)}
            />
          </div>

          <div className="drawer-section">
            <h3 className="drawer-section-title">Listing information</h3>
            <div className="detail-fields">
              {entries.map(([key, value]) => (
                <div className={`detail-field ${key === "application_url" ? "detail-field-wide" : ""}`} key={key}>
                  <span>{readableLabel(key)}</span>
                  <p className={key === "application_url" ? "break-all text-blue-700" : ""}>
                    {displayValue(value)}
                  </p>
                </div>
              ))}
              {description && (
                <div className="detail-field detail-field-wide">
                  <span>Description Snippet</span>
                  <p className="description-copy">{description}</p>
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="drawer-footer">
          <AssistedApplyActions
            listing={listing}
            status={status}
            matchedSkills={matchDetails?.matchedSkills || []}
            onStatusChange={onStatusChange}
            variant="drawer"
          />
        </div>
      </aside>
    </div>
  );
}

function App() {
  const [listings, setListings] = useState([]);
  const [updatedAt, setUpdatedAt] = useState("");
  const [dataSource, setDataSource] = useState("live");
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [savedStates, setSavedStates] = useState(readSavedStates);
  const [activeStatus, setActiveStatus] = useState("Not Applied");
  const [activeView, setActiveView] = useState("status");
  const [search, setSearch] = useState("");
  const [sourceFilter, setSourceFilter] = useState("");
  const [locationFilter, setLocationFilter] = useState("");
  const [qualityFilter, setQualityFilter] = useState("");
  const [trustFilter, setTrustFilter] = useState("");
  const [hideCaution, setHideCaution] = useState(false);
  const [selectedListing, setSelectedListing] = useState(null);
  const [resumeProfile, setResumeProfile] = useState(readResumeProfile);
  const [resumeDialogOpen, setResumeDialogOpen] = useState(false);
  const [aiVerdicts, setAiVerdicts] = useState(readCachedAiVerdicts);
  const [sortBy, setSortBy] = useState("newest");
  const [showStrongMatches, setShowStrongMatches] = useState(false);
  const [undoAction, setUndoAction] = useState(null);

  useEffect(() => {
    let cancelled = false;

    async function loadListings() {
      setLoading(true);
      setLoadError("");

      try {
        const response = await fetch(DATA_URL, { cache: "no-store" });
        if (!response.ok) throw new Error(`Live feed returned HTTP ${response.status}`);
        const payload = await response.json();
        if (!isDataset(payload)) throw new Error("Live feed has an unexpected data format");
        if (cancelled) return;
        setListings(payload.internships);
        setUpdatedAt(payload.updated_at || "");
        setDataSource("live");
      } catch (liveError) {
        try {
          const localUrl = `${import.meta.env.BASE_URL}internships.json`;
          const localResponse = await fetch(localUrl, { cache: "no-store" });
          if (!localResponse.ok) {
            throw new Error(`Local dataset returned HTTP ${localResponse.status}`);
          }
          const payload = await localResponse.json();
          if (!isDataset(payload)) throw new Error("Local dataset has an unexpected data format");
          if (cancelled) return;
          setListings(payload.internships);
          setUpdatedAt(payload.updated_at || "");
          setDataSource("local");
        } catch (localError) {
          if (cancelled) return;
          setLoadError(
            `Could not load internship data. Live feed: ${liveError.message}. Local fallback: ${localError.message}.`,
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    loadListings();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(savedStates));
    } catch (error) {
      console.error("Could not save internship tracking data:", error);
    }
  }, [savedStates]);

  useEffect(() => {
    try {
      if (resumeProfile) {
        localStorage.setItem(RESUME_STORAGE_KEY, JSON.stringify(resumeProfile));
      } else {
        localStorage.removeItem(RESUME_STORAGE_KEY);
      }
    } catch (error) {
      console.error("Could not save the resume profile:", error);
    }
  }, [resumeProfile]);

  useEffect(() => {
    if (!undoAction) return undefined;
    const timeoutId = window.setTimeout(() => setUndoAction(null), 5000);
    return () => window.clearTimeout(timeoutId);
  }, [undoAction]);

  useEffect(() => {
    const refreshAiVerdicts = (event) => {
      if (event.key === AI_VERIFICATION_STORAGE_KEY) {
        setAiVerdicts(readCachedAiVerdicts());
      }
    };
    window.addEventListener("storage", refreshAiVerdicts);
    return () => window.removeEventListener("storage", refreshAiVerdicts);
  }, []);

  const getStatus = (listing) => savedStates[getListingKey(listing)]?.status || "Not Applied";
  const getSavedState = (listing) =>
    savedStates[getListingKey(listing)] || { status: "Not Applied", notes: "" };

  function updateListing(listing, changes) {
    const key = getListingKey(listing);
    setSavedStates((current) => {
      const existing = current[key] || { status: "Not Applied", notes: "" };
      return {
        ...current,
        [key]: {
          ...existing,
          ...changes,
          status: existing.status || "Not Applied",
        },
      };
    });
  }

  function changeListingStatus(listing, nextStatus) {
    const key = getListingKey(listing);
    const previous = savedStates[key] || { status: "Not Applied", notes: "" };
    const previousStatus = previous.status || "Not Applied";
    if (previousStatus === nextStatus) return;

    const previousAppliedDate = previous.appliedDate;
    const today = new Date().toISOString().slice(0, 10);
    setSavedStates((current) => {
      const existing = current[key] || { status: "Not Applied", notes: "" };
      const currentStatus = existing.status || "Not Applied";
      const updated = { ...existing, status: nextStatus };
      if (nextStatus === "Applied") {
        updated.appliedDate =
          currentStatus === "Applied" ? existing.appliedDate || today : today;
      } else {
        delete updated.appliedDate;
      }
      return { ...current, [key]: updated };
    });
    setUndoAction({
      key,
      listingTitle: listing.title || "Opportunity",
      previousStatus,
      previousAppliedDate,
      nextStatus,
    });
  }

  function undoStatusChange() {
    if (!undoAction) return;
    const action = undoAction;
    setSavedStates((current) => {
      const existing = current[action.key] || { status: "Not Applied", notes: "" };
      if ((existing.status || "Not Applied") !== action.nextStatus) return current;
      const restored = { ...existing, status: action.previousStatus };
      if (action.previousAppliedDate === undefined) {
        delete restored.appliedDate;
      } else {
        restored.appliedDate = action.previousAppliedDate;
      }
      return { ...current, [action.key]: restored };
    });
    setUndoAction(null);
  }

  const counts = useMemo(() => {
    const result = Object.fromEntries(STATUS_OPTIONS.map((status) => [status, 0]));
    for (const listing of listings) result[getStatus(listing)] += 1;
    return result;
  }, [listings, savedStates]);

  const sourceOptions = useMemo(
    () =>
      [...new Set(listings.map((listing) => listing.source_platform).filter(Boolean))].sort(),
    [listings],
  );
  const locationOptions = useMemo(
    () =>
      [...new Set(listings.map((listing) => listing.location).filter(Boolean))].sort(),
    [listings],
  );

  const sourceCounts = useMemo(() => {
    const remainder = [...listings];
    return SOURCE_GROUPS.map((group) => {
      const matches = remainder.filter((listing) =>
        group.match.test(listing.source_platform || ""),
      );
      for (const listing of matches) remainder.splice(remainder.indexOf(listing), 1);
      return { ...group, count: matches.length };
    }).concat([{ label: "Other sources", color: "slate", count: remainder.length }]);
  }, [listings]);

  const matchByListing = useMemo(() => {
    if (!resumeProfile) return new Map();
    return new Map(
      listings.map((listing) => [
        listing,
        scoreListingMatch(listing, resumeProfile.skills),
      ]),
    );
  }, [listings, resumeProfile]);

  const trustByListing = useMemo(
    () =>
      new Map(
        listings.map((listing) => [
          listing,
          scoreTrust({ ...listing, notes: getSavedState(listing).notes }),
        ]),
      ),
    [listings, savedStates],
  );

  const highTrustCount = useMemo(
    () => [...trustByListing.values()].filter((result) => result.tier === "High").length,
    [trustByListing],
  );

  const readyToApplyListings = useMemo(
    () =>
      listings.filter((listing) => {
        const status = getStatus(listing);
        if (status !== "Not Applied" && status !== "Saved") return false;
        if (aiVerdicts[normalizeCompanyName(listing.company)] === "Avoid") return false;

        const matchScore = resumeProfile
          ? matchByListing.get(listing)?.score ?? 0
          : null;
        return isEligibleForApplyQueue(
          listing,
          matchScore,
          trustByListing.get(listing),
        );
      }),
    [listings, savedStates, aiVerdicts, resumeProfile, matchByListing, trustByListing],
  );

  const readyListingSet = useMemo(
    () => new Set(readyToApplyListings),
    [readyToApplyListings],
  );

  const visibleListings = useMemo(() => {
    const query = search.trim().toLowerCase();
    return listings.filter((listing) => {
      if (activeView === "queue") {
        if (!readyListingSet.has(listing)) return false;
      } else if (getStatus(listing) !== activeStatus) {
        return false;
      }
      if (sourceFilter && listing.source_platform !== sourceFilter) return false;
      if (qualityFilter && (listing.quality_status || "Verified") !== qualityFilter) return false;
      const trustTier = trustByListing.get(listing)?.tier;
      if (hideCaution && trustTier === "Caution") return false;
      if (trustFilter === "high" && trustTier !== "High") return false;
      if (trustFilter === "medium-plus" && trustTier === "Caution") return false;
      if (trustFilter === "caution" && trustTier !== "Caution") return false;
      if (
        resumeProfile &&
        showStrongMatches &&
        (matchByListing.get(listing)?.score || 0) < 50
      ) {
        return false;
      }
      if (locationFilter === "Remote") {
        if (
          !/remote/i.test(listing.work_mode || "") &&
          !/remote/i.test(listing.location || "")
        ) {
          return false;
        }
      } else if (
        locationFilter &&
        !(listing.location || "").toLowerCase().includes(locationFilter.toLowerCase())
      ) {
        return false;
      }
      if (query) {
        const searchable = [
          listing.title,
          listing.company,
          listing.location,
          listing.source_platform,
          listing.description_snippet,
          ...(Array.isArray(listing.required_skills) ? listing.required_skills : []),
        ]
          .join(" ")
          .toLowerCase();
        if (!searchable.includes(query)) return false;
      }
      return true;
    });
  }, [
    listings,
    activeView,
    activeStatus,
    readyListingSet,
    sourceFilter,
    qualityFilter,
    trustFilter,
    hideCaution,
    locationFilter,
    search,
    savedStates,
    resumeProfile,
    showStrongMatches,
    matchByListing,
    trustByListing,
  ]);

  const sortedListings = useMemo(() => {
    const sorted = [...visibleListings];

    if (activeView === "queue") {
      sorted.sort((left, right) => {
        const leftAiGenuine =
          aiVerdicts[normalizeCompanyName(left.company)] === "Genuine";
        const rightAiGenuine =
          aiVerdicts[normalizeCompanyName(right.company)] === "Genuine";
        if (leftAiGenuine !== rightAiGenuine) return leftAiGenuine ? -1 : 1;

        const leftMatch = matchByListing.get(left)?.score || 0;
        const rightMatch = matchByListing.get(right)?.score || 0;
        const leftTrust = trustByListing.get(left)?.score || 0;
        const rightTrust = trustByListing.get(right)?.score || 0;
        return (
          rightMatch + rightTrust - (leftMatch + leftTrust) ||
          rightMatch - leftMatch ||
          compareNewest(left, right)
        );
      });
    } else if (sortBy === "best-match") {
      sorted.sort(
        (left, right) =>
          (matchByListing.get(right)?.score || 0) -
            (matchByListing.get(left)?.score || 0) ||
          compareNewest(left, right),
      );
    } else if (sortBy === "best-match-trust") {
      sorted.sort((left, right) => {
        const leftMatch = matchByListing.get(left)?.score || 0;
        const rightMatch = matchByListing.get(right)?.score || 0;
        const leftTrust = trustByListing.get(left)?.score || 0;
        const rightTrust = trustByListing.get(right)?.score || 0;
        return (
          rightMatch + rightTrust - (leftMatch + leftTrust) ||
          rightMatch - leftMatch ||
          compareNewest(left, right)
        );
      });
    } else if (sortBy === "company") {
      sorted.sort(
        (left, right) =>
          String(left.company || "").localeCompare(String(right.company || ""), undefined, {
            sensitivity: "base",
          }) || compareNewest(left, right),
      );
    } else {
      sorted.sort(compareNewest);
    }
    return sorted;
  }, [visibleListings, activeView, sortBy, matchByListing, trustByListing, aiVerdicts]);

  function updateResumeProfile(profile) {
    setResumeProfile(profile);
    if (!profile) {
      setSortBy("newest");
      setShowStrongMatches(false);
    }
  }

  function updateAiVerdict(companyKey, verdict) {
    setAiVerdicts((current) => ({ ...current, [companyKey]: verdict }));
  }

  const remoteCount = listings.filter(
    (listing) =>
      /remote/i.test(listing.work_mode || "") || /remote/i.test(listing.location || ""),
  ).length;
  const resultsTotal =
    activeView === "queue" ? readyToApplyListings.length : listings.length;

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <a className="brand" href="#" aria-label="Internship Atlas home">
            <span className="brand-mark">
              <BriefcaseBusiness size={20} />
            </span>
            <span>
              <strong>Internship Atlas</strong>
              <small>OPPORTUNITY TRACKER</small>
            </span>
          </a>

          <div className="topbar-center">
            <span className="topbar-active">
              <span className="nav-indicator" />
              Internship board
            </span>
          </div>

          <div className="topbar-right">
            <ResumeProfile
              profile={resumeProfile}
              onProfileChange={updateResumeProfile}
              open={resumeDialogOpen}
              onOpenChange={setResumeDialogOpen}
            />
            <span className={`sync-pill ${dataSource === "local" ? "sync-local" : ""}`}>
              <span className="sync-dot" />
              {dataSource === "local" ? "Local snapshot" : "Live feed"}
            </span>
            <div className="profile-avatar" aria-label="Personal workspace">
              R
            </div>
          </div>
        </div>
      </header>

      <main className="dashboard">
        <section className="page-heading">
          <div>
            <p className="eyebrow">
              <Sparkles size={14} />
              YOUR CAREER, IN FOCUS
            </p>
            <h1>Find your next opportunity.</h1>
            <p className="page-subtitle">
              A clear view of internships worth your time — and where each application stands.
            </p>
          </div>
          <div className="updated-label">
            <span className="updated-icon">
              <RefreshCw size={15} />
            </span>
            <span>
              <strong>{loading ? "Syncing listings" : "Opportunity feed"}</strong>
              <small>{updatedAt ? `Updated ${formatDate(updatedAt)}` : "Latest available roles"}</small>
            </span>
          </div>
        </section>

        {dataSource === "local" && (
          <div className="fallback-notice">
            <RefreshCw size={15} />
            Live feed is unavailable. Showing the repository&apos;s local internship snapshot.
          </div>
        )}

        <section className="summary-grid" aria-label="Internship summary">
          <StatCard
            label="Total roles"
            value={listings.length}
            icon={BriefcaseBusiness}
            tone="stat-indigo"
            detail="in your feed"
          />
          <StatCard
            label="Not applied"
            value={counts["Not Applied"] || 0}
            icon={Clock3}
            tone="stat-sky"
            detail="ready to explore"
          />
          <StatCard
            label="Applications"
            value={counts.Applied || 0}
            icon={CircleCheck}
            tone="stat-green"
            detail="sent so far"
          />
          <StatCard
            label="High Trust"
            value={highTrustCount}
            icon={ShieldCheck}
            tone="stat-trust"
            detail="trust-screened"
          />
          <div className="source-summary">
            <div className="source-summary-heading">
              <span className="source-summary-icon">
                <SlidersHorizontal size={16} />
              </span>
              <div>
                <p className="stat-label">Sources</p>
                <p className="source-summary-subtitle">Listings by platform</p>
              </div>
            </div>
            <div className="source-counts">
              {sourceCounts.map((source) => (
                <span className={`source-count source-count-${source.color}`} key={source.label}>
                  <b>{source.count}</b>
                  {source.label}
                </span>
              ))}
            </div>
          </div>
        </section>

        <section className="board-section">
          <div className="board-top">
            <div>
              <h2>{activeView === "queue" ? "Ready to Apply" : "Your opportunities"}</h2>
              <p>
                {activeView === "queue"
                  ? "A focused queue of roles that pass your trust and match checks."
                  : "Keep promising roles moving through your pipeline."}
              </p>
            </div>
            <div className="board-total">
              <span className="board-total-dot" />
              {activeView === "queue"
                ? `${readyToApplyListings.length.toLocaleString()} ready`
                : `${listings.length.toLocaleString()} roles tracked`}
            </div>
          </div>

          <div className="status-tabs" role="tablist" aria-label="Application views">
            {STATUS_OPTIONS.map((status) => (
              <button
                className={`status-tab ${
                  activeView === "status" && activeStatus === status ? "status-tab-active" : ""
                }`}
                key={status}
                type="button"
                role="tab"
                aria-selected={activeView === "status" && activeStatus === status}
                onClick={() => {
                  setActiveView("status");
                  setActiveStatus(status);
                }}
              >
                {status === "Applied" && <Check size={15} />}
                {status === "Saved" && <Bookmark size={14} />}
                {status === "Interview" && <CalendarDays size={14} />}
                {status === "Rejected" && <X size={14} />}
                {status}
                <span className="tab-count">{counts[status] || 0}</span>
              </button>
            ))}
            <button
              className={`status-tab ${activeView === "queue" ? "status-tab-active" : ""}`}
              type="button"
              role="tab"
              aria-selected={activeView === "queue"}
              onClick={() => setActiveView("queue")}
            >
              <CircleCheck size={15} />
              Ready to Apply
              <span className="tab-count">{readyToApplyListings.length}</span>
            </button>
          </div>

          <div className="filter-bar">
            <label className="search-box">
              <Search size={17} />
              <input
                type="search"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search roles, companies, skills..."
                aria-label="Search internships"
              />
              {search && (
                <button type="button" onClick={() => setSearch("")} aria-label="Clear search">
                  <X size={15} />
                </button>
              )}
            </label>
            <label className="filter-select">
              <span>Source</span>
              <select value={sourceFilter} onChange={(event) => setSourceFilter(event.target.value)}>
                <option value="">All sources</option>
                {sourceOptions.map((source) => (
                  <option key={source} value={source}>
                    {source}
                  </option>
                ))}
              </select>
              <ChevronDown size={14} />
            </label>
            <label className="filter-select">
              <span>Location</span>
              <select
                value={locationFilter}
                onChange={(event) => setLocationFilter(event.target.value)}
              >
                <option value="">All locations</option>
                <option value="Remote">Remote ({remoteCount})</option>
                {locationOptions.map((location) => (
                  <option key={location} value={location}>
                    {location}
                  </option>
                ))}
              </select>
              <ChevronDown size={14} />
            </label>
            <label className="filter-select filter-quality">
              <span>Quality</span>
              <select
                value={qualityFilter}
                onChange={(event) => setQualityFilter(event.target.value)}
              >
                <option value="">All quality</option>
                <option value="Verified">Verified</option>
                <option value="Review">Review</option>
              </select>
              <ChevronDown size={14} />
            </label>
            <label className="filter-select filter-trust">
              <span>Trust Level</span>
              <select value={trustFilter} onChange={(event) => setTrustFilter(event.target.value)}>
                <option value="">All Trust Levels</option>
                <option value="high">High Trust Only</option>
                <option value="medium-plus">Medium &amp; Above</option>
                <option value="caution">Caution (Review)</option>
              </select>
              <ChevronDown size={14} />
            </label>
          </div>

          <div className={`match-toolbar ${resumeProfile ? "" : "match-toolbar-inactive"}`}>
            <div className="match-toolbar-copy">
              <Sparkles size={15} />
              <span>
                {resumeProfile
                  ? `${resumeProfile.skills.length} resume skills ready for matching`
                  : "Upload a resume to enable match scoring controls"}
              </span>
            </div>
            <label className="filter-select match-sort">
              <span>Sort by</span>
              <select
                value={activeView === "queue" ? "best-match-trust" : sortBy}
                disabled={!resumeProfile || activeView === "queue"}
                onChange={(event) => setSortBy(event.target.value)}
                aria-label="Sort internships"
              >
                <option value="newest">Newest</option>
                <option value="best-match">Best Match %</option>
                <option value="best-match-trust" disabled={!resumeProfile}>
                  Best Match + Trust
                </option>
                <option value="company">Company A–Z</option>
              </select>
              <ChevronDown size={14} />
            </label>
            <label className="match-toggle">
              <input
                type="checkbox"
                checked={showStrongMatches}
                disabled={!resumeProfile}
                onChange={(event) => setShowStrongMatches(event.target.checked)}
              />
              <span>Show ≥ 50% Match</span>
            </label>
            <button
              className={`trust-toggle ${hideCaution ? "trust-toggle-active" : ""}`}
              type="button"
              aria-pressed={hideCaution}
              onClick={() => setHideCaution((current) => !current)}
            >
              <ShieldCheck size={14} />
              {hideCaution ? "Caution Hidden" : "Hide Caution"}
            </button>
          </div>

          {activeView === "queue" && !resumeProfile && (
            <div className="queue-resume-prompt">
              <span className="queue-prompt-icon">
                <Sparkles size={16} />
              </span>
              <p>
                Upload your resume to require a 50%+ match and see matched skills. Until then,
                this queue uses trust screening and excludes cached AI Avoid verdicts.
              </p>
              <button type="button" onClick={() => setResumeDialogOpen(true)}>
                Open Resume Profile
              </button>
            </div>
          )}

          <div className="results-caption">
            <span>
              Showing <strong>{visibleListings.length.toLocaleString()}</strong> of{" "}
              <strong>{resultsTotal.toLocaleString()}</strong> opportunities
            </span>
            <span className="results-caption-right">
              <span className="quality-dot" />
              Verified roles are quality-screened
            </span>
          </div>

          {loading ? (
            <div className="listing-grid skeleton-grid" aria-label="Loading internships" aria-busy="true">
              {Array.from({ length: 4 }, (_, index) => (
                <div className="listing-skeleton" key={index}>
                  <span className="skeleton-line skeleton-source" />
                  <span className="skeleton-line skeleton-title" />
                  <span className="skeleton-line skeleton-company" />
                  <span className="skeleton-line skeleton-location" />
                  <span className="skeleton-divider" />
                  <span className="skeleton-line skeleton-action" />
                </div>
              ))}
            </div>
          ) : loadError ? (
            <div className="empty-state">
              <span className="empty-state-icon empty-state-error">
                <X size={21} />
              </span>
              <h3>Couldn&apos;t load the internship feed</h3>
              <p>{loadError}</p>
              <button className="secondary-button mt-4" type="button" onClick={() => location.reload()}>
                <RefreshCw size={15} /> Try again
              </button>
            </div>
          ) : sortedListings.length ? (
            <div className="listing-grid">
              {sortedListings.map((listing) => (
                <ListingCard
                  key={getListingKey(listing)}
                  listing={listing}
                  status={getStatus(listing)}
                  matchDetails={resumeProfile ? matchByListing.get(listing) : null}
                  trustResult={trustByListing.get(listing)}
                  queueMode={activeView === "queue"}
                  qualificationReason={
                    activeView === "queue"
                      ? getQueueQualificationReason(
                          resumeProfile ? matchByListing.get(listing) : null,
                          trustByListing.get(listing),
                          aiVerdicts[normalizeCompanyName(listing.company)],
                        )
                      : ""
                  }
                  onOpen={() => setSelectedListing(listing)}
                  onStatusChange={(status) => changeListingStatus(listing, status)}
                />
              ))}
            </div>
          ) : (
            <div className="empty-state">
              <span className="empty-state-icon">
                <Search size={21} />
              </span>
              <h3>
                {activeView === "queue"
                  ? "No roles are ready to apply yet"
                  : activeStatus === "Not Applied"
                    ? "You’re all caught up"
                    : `No ${activeStatus.toLowerCase()} opportunities yet`}
              </h3>
              <p>
                {activeView === "queue"
                  ? readyToApplyListings.length
                    ? "No eligible roles match the current filters. Clear filters to review the queue."
                    : "Queue entries must be Not Applied or Saved, pass the trust check, and avoid a cached AI Avoid verdict. With a resume, they also need a 50%+ match."
                  : activeStatus === "Not Applied"
                    ? "Try another status tab or clear a filter to see more internships."
                    : "Change a listing’s status to see it appear in this view."}
              </p>
              {(activeView !== "queue" || readyToApplyListings.length > 0) && (
                <button
                  className="secondary-button mt-4"
                  type="button"
                  onClick={() => {
                    setSearch("");
                    setSourceFilter("");
                    setLocationFilter("");
                    setQualityFilter("");
                    setTrustFilter("");
                    setHideCaution(false);
                  }}
                >
                  Clear filters
                </button>
              )}
            </div>
          )}
        </section>

        <footer className="dashboard-footer">
          <span>Internship Atlas</span>
          <span>
            <span className="footer-green-dot" />
            {dataSource === "local" ? "Offline snapshot" : "Personal tracking stays on this device"}
          </span>
        </footer>
      </main>

      {selectedListing && (
        <DetailDrawer
          listing={selectedListing}
          status={getStatus(selectedListing)}
          savedState={getSavedState(selectedListing)}
          matchDetails={resumeProfile ? matchByListing.get(selectedListing) : null}
          trustResult={trustByListing.get(selectedListing)}
          onAiVerificationChange={updateAiVerdict}
          onClose={() => setSelectedListing(null)}
          onStatusChange={(status) => changeListingStatus(selectedListing, status)}
          onNotesChange={(notes) => updateListing(selectedListing, { notes })}
        />
      )}
      {undoAction && (
        <div className="undo-toast" role="status" aria-live="polite">
          <span className="undo-toast-dot" />
          <span className="undo-toast-copy">
            <strong>Status updated</strong>
            <small>{undoAction.listingTitle} · {undoAction.nextStatus}</small>
          </span>
          <button type="button" onClick={undoStatusChange}>
            Undo
          </button>
        </div>
      )}
    </div>
  );
}

export default App;
