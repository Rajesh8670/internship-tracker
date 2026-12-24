import { Compass } from "lucide-react";
import { formatDate } from "../utils/listingUtils.js";

export default function PageHeading({ loading, updatedAt, dataSource }) {
  return (
    <>
      <section className="page-heading">
        <div className="page-heading-main">
          <p className="eyebrow">
            <Compass size={13} strokeWidth={2.2} />
            Your career, in focus
          </p>
          <h1>Find your next opportunity.</h1>
          <p className="page-subtitle">
            A clear view of internships worth your time — and where each application stands.
          </p>
        </div>

        <div className="page-heading-meta">
          <span
            className={`page-heading-meta-dot ${loading ? "is-loading" : ""}`}
            aria-hidden="true"
          />
          <span className="page-heading-meta-copy">
            <strong>{loading ? "Syncing listings" : "Opportunity feed"}</strong>
            <small>
              {updatedAt ? `Updated ${formatDate(updatedAt)}` : "Latest available roles"}
            </small>
          </span>
        </div>
      </section>

      {dataSource === "local" && (
        <div className="fallback-notice" role="status">
          <strong>Offline snapshot</strong>
          <span>
            Live feed unavailable. Showing the repository&apos;s local internship snapshot.
          </span>
        </div>
      )}
    </>
  );
}