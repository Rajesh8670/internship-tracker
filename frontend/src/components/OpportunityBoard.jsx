import { normalizeCompanyName } from "../utils/companyVerificationCache.js";
import { getListingKey, getQueueQualificationReason } from "../utils/listingUtils.js";
import EmptyState from "./EmptyState.jsx";
import FilterBar from "./FilterBar.jsx";
import InternshipCard from "./InternshipCard.jsx";
import LoadingSkeleton from "./LoadingSkeleton.jsx";
import StatusTabs from "./StatusTabs.jsx";

export default function OpportunityBoard({
  listings,
  activeStatus,
  setActiveStatus,
  activeView,
  setActiveView,
  search,
  setSearch,
  sourceFilter,
  setSourceFilter,
  sourceOptions,
  locationFilter,
  setLocationFilter,
  locationOptions,
  remoteCount,
  indiaCount,
  qualityFilter,
  setQualityFilter,
  trustFilter,
  setTrustFilter,
  sortBy,
  setSortBy,
  showStrongMatches,
  setShowStrongMatches,
  hideCaution,
  setHideCaution,
  resumeProfile,
  onOpenResumeProfile,
  counts,
  readyToApplyListings,
  visibleListings,
  sortedListings,
  matchByListing,
  trustByListing,
  aiVerdicts,
  getStatus,
  onOpenListing,
  onStatusChange,
  onClearFilters,
  loading,
  loadError,
}) {
  const resultsTotal =
    activeView === "queue" ? readyToApplyListings.length : listings.length;

  return (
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

      <StatusTabs
        activeStatus={activeStatus}
        activeView={activeView}
        counts={counts}
        readyCount={readyToApplyListings.length}
        onStatusChange={(status) => {
          setActiveView("status");
          setActiveStatus(status);
        }}
        onViewChange={setActiveView}
      />

      <FilterBar
        activeView={activeView}
        resumeProfile={resumeProfile}
        search={search}
        onSearchChange={setSearch}
        sourceFilter={sourceFilter}
        onSourceFilterChange={setSourceFilter}
        sourceOptions={sourceOptions}
        locationFilter={locationFilter}
        onLocationFilterChange={setLocationFilter}
        locationOptions={locationOptions}
        remoteCount={remoteCount}
        indiaCount={indiaCount}
        qualityFilter={qualityFilter}
        onQualityFilterChange={setQualityFilter}
        trustFilter={trustFilter}
        onTrustFilterChange={setTrustFilter}
        sortBy={sortBy}
        onSortChange={setSortBy}
        showStrongMatches={showStrongMatches}
        onShowStrongMatchesChange={setShowStrongMatches}
        hideCaution={hideCaution}
        onHideCautionChange={setHideCaution}
        onOpenResumeProfile={onOpenResumeProfile}
      />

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
        <LoadingSkeleton />
      ) : loadError ? (
        <EmptyState
          activeView={activeView}
          activeStatus={activeStatus}
          readyCount={readyToApplyListings.length}
          loadError={loadError}
        />
      ) : sortedListings.length ? (
        <div className="listing-grid">
          {sortedListings.map((listing) => (
            <InternshipCard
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
              onOpen={() => onOpenListing(listing)}
              onStatusChange={(status) => onStatusChange(listing, status)}
            />
          ))}
        </div>
      ) : (
        <EmptyState
          activeView={activeView}
          activeStatus={activeStatus}
          readyCount={readyToApplyListings.length}
          onClearFilters={onClearFilters}
        />
      )}
    </section>
  );
}
