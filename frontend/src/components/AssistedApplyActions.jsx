import { useEffect, useRef, useState } from "react";
import { Check, Copy, ExternalLink } from "lucide-react";

function getApplicationUrl(listing) {
  const candidates = [
    listing.application_url,
    listing.applicationUrl,
    listing.url,
    listing.job_url,
    listing.jobUrl,
    listing.applyUrl,
    listing.link,
  ];

  for (const candidate of candidates) {
    if (typeof candidate !== "string" || !candidate.trim()) continue;
    try {
      const url = new URL(candidate);
      if (url.protocol === "https:" || url.protocol === "http:") return url.href;
    } catch {
      continue;
    }
  }
  return "";
}

function createIntroNote(listing, matchedSkills) {
  const company = String(listing.company || "the team").trim();
  const role = String(listing.title || "internship opportunity").trim();
  const skills = [...new Set(matchedSkills.filter((skill) => typeof skill === "string"))].slice(
    0,
    6,
  );
  const alignment = skills.length
    ? `My background with ${skills.join(", ")} aligns well with this opportunity.`
    : "I would welcome the chance to discuss how I can contribute to your team.";

  return `Hi ${company} team,\n\nI'm excited to apply for the ${role} opportunity. ${alignment}\n\nBest regards,`;
}

export default function AssistedApplyActions({
  listing,
  status,
  matchedSkills = [],
  onStatusChange,
  variant = "card",
}) {
  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState("");
  const feedbackTimeout = useRef(null);
  const applicationUrl = getApplicationUrl(listing);

  useEffect(
    () => () => {
      if (feedbackTimeout.current) window.clearTimeout(feedbackTimeout.current);
    },
    [],
  );

  async function copyIntroNote() {
    setCopyError("");
    setCopied(false);
    if (!navigator.clipboard?.writeText) {
      setCopyError("Clipboard access is unavailable in this browser.");
      return;
    }

    try {
      await navigator.clipboard.writeText(createIntroNote(listing, matchedSkills));
      setCopied(true);
      feedbackTimeout.current = window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopyError("Could not copy the intro note. Check browser clipboard permissions.");
    }
  }

  return (
    <div className={`assisted-actions assisted-actions-${variant}`}>
      {applicationUrl ? (
        <a
          className="assisted-action assisted-open"
          href={applicationUrl}
          target="_blank"
          rel="noopener noreferrer"
        >
          <ExternalLink size={14} />
          Open &amp; Apply
        </a>
      ) : (
        <button className="assisted-action assisted-open" type="button" disabled>
          <ExternalLink size={14} />
          Link unavailable
        </button>
      )}
      <button className="assisted-action assisted-copy" type="button" onClick={copyIntroNote}>
        <Copy size={14} />
        {copied ? "Copied!" : "Copy Intro Note"}
      </button>
      {status !== "Applied" && (
        <button
          className="assisted-action assisted-mark"
          type="button"
          onClick={() => onStatusChange("Applied")}
        >
          <Check size={14} />
          Mark Applied
        </button>
      )}
      {copyError && (
        <span className="assisted-copy-error" role="alert">
          {copyError}
        </span>
      )}
    </div>
  );
}
