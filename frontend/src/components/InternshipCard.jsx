import {
  ArrowUpRight,
  Bookmark,
  Building2,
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
