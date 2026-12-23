import { Bookmark, CalendarDays, Check, CircleCheck, X } from "lucide-react";
import { STATUS_OPTIONS } from "../constants/appConstants.js";

export default function StatusTabs({
  activeStatus,
  activeView,
  counts,
  readyCount,
  onStatusChange,
  onViewChange,
}) {
  return (
    <div className="status-tabs" role="tablist" aria-label="Application views">
      {STATUS_OPTIONS.map((status) => (
        <button
          className={`status-tab ${
            activeView === "status" && activeStatus === status ? "status-tab-active" : ""
          }`}
          key={status}
          type="button"
          role="tab"
          aria-selected={activeView === "status" && activeStatus === status}
          onClick={() => onStatusChange(status)}
        >
          {status === "Applied" && <Check size={15} />}
          {status === "Saved" && <Bookmark size={14} />}
          {status === "Interview" && <CalendarDays size={14} />}
          {status === "Rejected" && <X size={14} />}
          {status}
          <span className="tab-count">{counts[status] || 0}</span>
        </button>
      ))}
      <button
        className={`status-tab ${activeView === "queue" ? "status-tab-active" : ""}`}
        type="button"
        role="tab"
        aria-selected={activeView === "queue"}
        onClick={() => onViewChange("queue")}
      >
        <CircleCheck size={15} />
        Ready to Apply
        <span className="tab-count">{readyCount}</span>
      </button>
    </div>
  );
}
