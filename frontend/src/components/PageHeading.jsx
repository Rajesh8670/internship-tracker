import { RefreshCw, Sparkles } from "lucide-react";
import { formatDate } from "../utils/listingUtils.js";

export default function PageHeading({ loading, updatedAt, dataSource }) {
  return (
    <>
      <section className="page-heading">
        <div>
          <p className="eyebrow">
            <Sparkles size={14} />
            YOUR CAREER, IN FOCUS
          </p>
          <h1>Find your next opportunity.</h1>
          <p className="page-subtitle">
            A clear view of internships worth your time — and where each application stands.
          </p>
        </div>
        <div className="updated-label">
          <span className="updated-icon">
            <RefreshCw size={15} />
          </span>
          <span>
            <strong>{loading ? "Syncing listings" : "Opportunity feed"}</strong>
            <small>{updatedAt ? `Updated ${formatDate(updatedAt)}` : "Latest available roles"}</small>
          </span>
        </div>
      </section>

      {dataSource === "local" && (
        <div className="fallback-notice">
          <RefreshCw size={15} />
          Live feed is unavailable. Showing the repository&apos;s local internship snapshot.
        </div>
      )}
    </>
  );
}
