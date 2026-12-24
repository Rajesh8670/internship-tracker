import {
  ArrowUpRight,
  Bookmark,
  CalendarDays,
  Check,
  ChevronDown,
  MapPin,
  X,
} from "lucide-react";
import { STATUS_OPTIONS } from "../constants/appConstants.js";
import { formatDate } from "../utils/listingUtils.js";
import AssistedApplyActions from "./AssistedApplyActions.jsx";
import { MatchBadge, SourceBadge, StatusBadge, TrustBadge } from "./ListingBadges.jsx";

/* Deterministic pastel palette for company monograms — hash-based so each
   company always gets the same colour across renders and reloads. */
const AVATAR_COLORS = [
  { bg: "#ccfbf1", fg: "#0f766e" },
  { bg: "#dbeafe", fg: "#1d4ed8" },
  { bg: "#ede9fe", fg: "#6d28d9" },
  { bg: "#fce7f3", fg: "#9d174d" },
  { bg: "#ffedd5", fg: "#c2410c" },
  { bg: "#dcfce7", fg: "#15803d" },
  { bg: "#fef3c7", fg: "#b45309" },
  { bg: "#e0e7ff", fg: "#4338ca" },
];

function getCompanyIdentity(company) {
  const name = String(company || "?").trim() || "?";
  const words = name.split(/\s+/).filter(Boolean);
  let initials = "?";
  if (words.length === 1) initials = words[0].slice(0, 2).toUpperCase();
  else if (words.length > 1) initials = (words[0][0] + words[1][0]).toUpperCase();

  let hash = 0;
  for (let i = 0; i < name.length; i++) hash = (hash * 31 + name.charCodeAt(i)) | 0;
  const color = AVATAR_COLORS[Math.abs(hash) % AVATAR_COLORS.length];
  return { initials, ...color };
}

export default function InternshipCard({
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
  const identity = getCompanyIdentity(listing.company);

  function toggleStatus(nextStatus) {
    onStatusChange(status === nextStatus ? "Not Applied" : nextStatus);
  }

  return (
    <article className="listing-card">
      <button className="listing-card-main" type="button" onClick={onOpen}>
        {/* Row 1 — monogram + source/date + title + company */}
        <div className="listing-card-head">
          <span
            className="company-mark"
            style={{ background: identity.bg, color: identity.fg }}
            aria-hidden="true"
          >
            {identity.initials}
          </span>
          <div className="listing-card-heading">
            <div className="listing-card-source-row">
              <SourceBadge source={listing.source_platform} />
              <span className="listing-date">{formatDate(listing.posted_date)}</span>
            </div>
            <h3 className="listing-title">{listing.title || "Untitled opportunity"}</h3>
            <p className="listing-company">{listing.company || "Company not listed"}</p>
          </div>
        </div>

        {/* Row 2 — location */}
        <div className="listing-meta-row">
          <span className="listing-location">
            <MapPin size={15} />
            {listing.location || "Location not specified"}
            {remote && listing.location && !/remote/i.test(listing.location) && (
              <span className="remote-tag">Remote</span>
            )}
          </span>
        </div>

        {/* Row 3 — match + trust + quality */}
        {(matchDetails || trustResult) && (
          <div className="listing-signals">
            {matchDetails && <MatchBadge score={matchDetails.score} />}
            {trustResult && <TrustBadge trustResult={trustResult} />}
            <span
              className={`quality-badge ${
                listing.quality_status === "Review" ? "quality-review" : "quality-verified"
              }`}
            >
              {listing.quality_status === "Review" ? "Review" : "Verified"}
            </span>
          </div>
        )}

        {/* Queue qualification (only in queue view) */}
        {queueMode && (
          <div className="queue-qualification">
            <span>Why it qualifies</span>
            <p>{qualificationReason}</p>
          </div>
        )}

        {/* Row 4 — status + details hint */}
        <div className="listing-card-footer">
          <StatusBadge status={status} />
          <span className="card-open-hint">
            View details <ArrowUpRight size={15} />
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
              <Check size={15} />
              Applied
            </button>
            <button
              className={`quick-action ${status === "Saved" ? "quick-action-saved" : ""}`}
              type="button"
              onClick={() => toggleStatus("Saved")}
              aria-label="Toggle saved status"
              aria-pressed={status === "Saved"}
            >
              <Bookmark size={15} />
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
              <X size={15} />
              Reject
            </button>
            <button
              className={`quick-action ${status === "Interview" ? "quick-action-interview" : ""}`}
              type="button"
              onClick={() => toggleStatus("Interview")}
              aria-label="Toggle interview status"
              aria-pressed={status === "Interview"}
            >
              <CalendarDays size={15} />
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
          <ChevronDown size={15} />
        </label>
      </div>
    </article>
  );
}