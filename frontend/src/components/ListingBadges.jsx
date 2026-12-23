import { STATUS_STYLES } from "../constants/appConstants.js";
import { getSourceColor } from "../utils/listingUtils.js";

export function SourceBadge({ source }) {
  return (
    <span className={`source-badge ${getSourceColor(source)}`}>
      <span className="source-dot" />
      {source || "Other"}
    </span>
  );
}

export function StatusBadge({ status }) {
  return (
    <span className={`status-badge ${STATUS_STYLES[status] || STATUS_STYLES["Not Applied"]}`}>
      {status}
    </span>
  );
}

export function MatchBadge({ score }) {
  const tone = score >= 70 ? "match-high" : score >= 40 ? "match-medium" : "match-low";
  return (
    <span className={`match-badge ${tone}`} aria-label={`${score}% resume match`}>
      {score}% match
    </span>
  );
}

export function TrustBadge({ trustResult }) {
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
