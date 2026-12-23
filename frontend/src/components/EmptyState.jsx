import { RefreshCw, Search, X } from "lucide-react";

export default function EmptyState({
  activeView,
  activeStatus,
  readyCount,
  loadError,
  onClearFilters,
}) {
  if (loadError) {
    return (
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
    );
  }

  return (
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
          ? readyCount
            ? "No eligible roles match the current filters. Clear filters to review the queue."
            : "Queue entries must be Not Applied or Saved, pass the trust check, and avoid a cached AI Avoid verdict. With a resume, they also need a 50%+ match."
          : activeStatus === "Not Applied"
            ? "Try another status tab or clear a filter to see more internships."
            : "Change a listing’s status to see it appear in this view."}
      </p>
      {(activeView !== "queue" || readyCount > 0) && (
        <button className="secondary-button mt-4" type="button" onClick={onClearFilters}>
          Clear filters
        </button>
      )}
    </div>
  );
}
