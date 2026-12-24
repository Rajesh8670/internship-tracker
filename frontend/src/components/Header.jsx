import { BriefcaseBusiness } from "lucide-react";
import ResumeProfile from "./ResumeProfile.jsx";

export default function Header({
  dataSource,
  resumeProfile,
  onProfileChange,
  resumeDialogOpen,
  onResumeDialogOpenChange,
}) {
  return (
    <header className="topbar">
      <div className="topbar-inner">
        <a className="brand" href="#" aria-label="Internship Atlas home">
          <span className="brand-mark">
            <BriefcaseBusiness size={18} strokeWidth={2.4} />
          </span>
          <span>
            <strong>Internship Atlas</strong>
            <small>OPPORTUNITY TRACKER</small>
          </span>
        </a>

        <div className="topbar-right">
          <ResumeProfile
            profile={resumeProfile}
            onProfileChange={onProfileChange}
            open={resumeDialogOpen}
            onOpenChange={onResumeDialogOpenChange}
          />
          <span className="topbar-divider" aria-hidden="true" />
          <span className={`sync-pill ${dataSource === "local" ? "sync-local" : ""}`}>
            <span className="sync-dot" />
            {dataSource === "local" ? "Local snapshot" : "Live feed"}
          </span>
        </div>
      </div>
    </header>
  );
}