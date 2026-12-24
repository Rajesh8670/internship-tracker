import { ChevronDown, Search, ShieldCheck, Sparkles, X } from "lucide-react";

export default function FilterBar({
  activeView,
  resumeProfile,
  search,
  onSearchChange,
  sourceFilter,
  onSourceFilterChange,
  sourceOptions,
  locationFilter,
  onLocationFilterChange,
  locationOptions,
  remoteCount,
  indiaCount,
  qualityFilter,
  onQualityFilterChange,
  trustFilter,
  onTrustFilterChange,
  sortBy,
  onSortChange,
  showStrongMatches,
  onShowStrongMatchesChange,
  hideCaution,
  onHideCautionChange,
  onOpenResumeProfile,
}) {
  return (
    <>
      <div className="filter-bar">
        <label className="search-box">
          <Search size={17} />
          <input
            type="search"
            value={search}
            onChange={(event) => onSearchChange(event.target.value)}
            placeholder="Search roles, companies, skills..."
            aria-label="Search internships"
          />
          {search && (
            <button type="button" onClick={() => onSearchChange("")} aria-label="Clear search">
              <X size={15} />
            </button>
          )}
        </label>
        <label className="filter-select">
          <span>Source</span>
          <select value={sourceFilter} onChange={(event) => onSourceFilterChange(event.target.value)}>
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
            onChange={(event) => onLocationFilterChange(event.target.value)}
          >
            <option value="">All locations</option>
            <option value="India">India ({indiaCount})</option>
            <option value="Remote">Remote ({remoteCount})</option>
            {locationOptions
              .filter((location) => !["india", "remote"].includes(location.toLowerCase()))
              .map((location) => (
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
            onChange={(event) => onQualityFilterChange(event.target.value)}
          >
            <option value="">All quality</option>
            <option value="Verified">Verified</option>
            <option value="Review">Review</option>
          </select>
          <ChevronDown size={14} />
        </label>
        <label className="filter-select filter-trust">
          <span>Trust Level</span>
          <select value={trustFilter} onChange={(event) => onTrustFilterChange(event.target.value)}>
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
            onChange={(event) => onSortChange(event.target.value)}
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
            onChange={(event) => onShowStrongMatchesChange(event.target.checked)}
          />
          <span>Show ≥ 50% Match</span>
        </label>
        <button
          className={`trust-toggle ${hideCaution ? "trust-toggle-active" : ""}`}
          type="button"
          aria-pressed={hideCaution}
          onClick={() => onHideCautionChange((current) => !current)}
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
          <button type="button" onClick={onOpenResumeProfile}>
            Open Resume Profile
          </button>
        </div>
      )}
    </>
  );
}
