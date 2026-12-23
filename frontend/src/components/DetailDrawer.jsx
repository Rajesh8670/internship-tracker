import { useEffect } from "react";
import {
  Building2,
  CalendarDays,
  ChevronDown,
  CircleCheck,
  ExternalLink,
  FileText,
  X,
} from "lucide-react";
import { STATUS_OPTIONS } from "../constants/appConstants.js";
import { descriptionAsText, displayValue, formatDate, readableLabel } from "../utils/listingUtils.js";
import AssistedApplyActions from "./AssistedApplyActions.jsx";
import CompanyAiVerification from "./CompanyAiVerification.jsx";
import { MatchBadge, SourceBadge, StatusBadge, TrustBadge } from "./ListingBadges.jsx";

export default function DetailDrawer({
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
