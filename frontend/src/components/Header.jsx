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
            <BriefcaseBusiness size={20} />
          </span>
          <span>
            <strong>Internship Atlas</strong>
            <small>OPPORTUNITY TRACKER</small>
          </span>
        </a>

        <div className="topbar-center">
          <span className="topbar-active">
            <span className="nav-indicator" />
            Internship board
          </span>
        </div>

        <div className="topbar-right">
          <ResumeProfile
            profile={resumeProfile}
            onProfileChange={onProfileChange}
            open={resumeDialogOpen}
            onOpenChange={onResumeDialogOpenChange}
          />
          <span className={`sync-pill ${dataSource === "local" ? "sync-local" : ""}`}>
            <span className="sync-dot" />
            {dataSource === "local" ? "Local snapshot" : "Live feed"}
          </span>
          <div className="profile-avatar" aria-label="Personal workspace">
            R
          </div>
        </div>
      </div>
    </header>
  );
}
