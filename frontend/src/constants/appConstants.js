export const DATA_URL =
  "https://raw.githubusercontent.com/Rajesh8670/internship-tracker/main/internships.json";

export const STORAGE_KEYS = {
  listings: "internship-atlas:listings:v1",
  resume: "internship-atlas:resume:v1",
};

export const STATUS_OPTIONS = ["Not Applied", "Saved", "Applied", "Interview", "Rejected"];

export const FILTER_DEFAULTS = {
  activeStatus: "Not Applied",
  activeView: "status",
  search: "",
  sourceFilter: "",
  locationFilter: "India",
  qualityFilter: "",
  trustFilter: "",
  hideCaution: false,
  sortBy: "best-match",
  showStrongMatches: false,
};

export const SOURCE_GROUPS = [
  { label: "LinkedIn", match: /linkedin/i, color: "blue" },
  { label: "Naukri", match: /naukri/i, color: "violet" },
  { label: "Internshala", match: /internshala/i, color: "orange" },
  { label: "Greenhouse / Lever", match: /greenhouse|lever/i, color: "emerald" },
];

export const STATUS_STYLES = {
  "Not Applied": "bg-slate-100 text-slate-600",
  Saved: "bg-amber-50 text-amber-700",
  Applied: "bg-blue-50 text-blue-700",
  Interview: "bg-violet-50 text-violet-700",
  Rejected: "bg-rose-50 text-rose-700",
};
