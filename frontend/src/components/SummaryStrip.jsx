import {
  BriefcaseBusiness,
  CircleCheck,
  Clock3,
  ShieldCheck,
  SlidersHorizontal,
} from "lucide-react";

function StatCard({ label, value, icon: Icon, tone, detail }) {
  return (
    <div className="stat-card">
      <div className={`stat-icon ${tone}`}>
        <Icon size={18} strokeWidth={2.1} />
      </div>
      <div className="min-w-0">
        <p className="stat-label">{label}</p>
        <div className="flex items-end gap-2">
          <p className="stat-value">{value.toLocaleString()}</p>
          {detail && <span className="stat-detail">{detail}</span>}
        </div>
      </div>
    </div>
  );
}

export default function SummaryStrip({
  listings,
  counts,
  highTrustCount,
  sourceCounts,
}) {
  return (
    <section className="summary-grid" aria-label="Internship summary">
      <StatCard
        label="Total roles"
        value={listings.length}
        icon={BriefcaseBusiness}
        tone="stat-indigo"
        detail="in your feed"
      />
      <StatCard
        label="Not applied"
        value={counts["Not Applied"] || 0}
        icon={Clock3}
        tone="stat-sky"
        detail="ready to explore"
      />
      <StatCard
        label="Applications"
        value={counts.Applied || 0}
        icon={CircleCheck}
        tone="stat-green"
        detail="sent so far"
      />
      <StatCard
        label="High Trust"
        value={highTrustCount}
        icon={ShieldCheck}
        tone="stat-trust"
        detail="trust-screened"
      />
      <div className="source-summary">
        <div className="source-summary-heading">
          <span className="source-summary-icon">
            <SlidersHorizontal size={16} />
          </span>
          <div>
            <p className="stat-label">Sources</p>
            <p className="source-summary-subtitle">Listings by platform</p>
          </div>
        </div>
        <div className="source-counts">
          {sourceCounts.map((source) => (
            <span className={`source-count source-count-${source.color}`} key={source.label}>
              <b>{source.count}</b>
              {source.label}
            </span>
          ))}
        </div>
      </div>
    </section>
  );
}
