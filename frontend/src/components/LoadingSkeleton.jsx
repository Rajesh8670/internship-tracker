export default function LoadingSkeleton() {
  return (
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
  );
}
