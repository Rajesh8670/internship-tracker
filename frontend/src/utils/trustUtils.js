const ATS_HOSTS = [
  "greenhouse.io",
  "lever.co",
  "ashbyhq.com",
  "smartrecruiters.com",
  "workable.com",
  "recruitee.com",
  "myworkdayjobs.com",
  "icims.com",
];

const JOB_BOARD_HOSTS = [
  "linkedin.com",
  "naukri.com",
  "internshala.com",
  "github.com",
];

const SUSPICIOUS_HOSTS = ["bit.ly", "tinyurl.com", "forms.gle", "t.me", "wa.me"];

const RED_FLAG_PHRASES = [
  "registration fee",
  "security deposit",
  "pay to apply",
  "training fee",
  "paid training",
  "certificate fee",
  "guaranteed placement",
  "earn daily",
  "whatsapp only",
  "telegram",
  "dm to apply",
];

const GENERIC_COMPANIES = new Set([
  "",
  "confidential",
  "hiring team",
  "unknown",
  "not specified",
  "company not listed",
  "n/a",
  "na",
  "none",
]);

const GENERIC_TITLES = new Set([
  "",
  "unknown",
  "not specified",
  "untitled opportunity",
  "n/a",
  "na",
  "none",
]);

const URL_FIELDS = [
  "application_url",
  "applicationUrl",
  "url",
  "job_url",
  "jobUrl",
  "applyUrl",
  "link",
];

function firstText(listing, fields) {
  for (const field of fields) {
    const value = listing[field] ?? listing[readableField(field)];
    if (typeof value === "string" && value.trim()) return value.trim();
  }
  return "";
}

function readableField(field) {
  return field.replace(/_/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function getUrls(listing) {
  const urls =
    URL_FIELDS.flatMap((field) => {
      const value = listing[field] ?? listing[readableField(field)];
      return Array.isArray(value) ? value : [value];
    })
      .filter((value) => typeof value === "string" && value.trim())
      .map((value) => value.trim());
  return [...new Set(urls)];
}

function parseUrl(value) {
  try {
    return new URL(value);
  } catch {
    return null;
  }
}

function hostMatches(hostname, domain) {
  return hostname === domain || hostname.endsWith(`.${domain}`);
}

function isGeneric(value, genericValues) {
  return genericValues.has(value.trim().toLowerCase());
}

function listingText(listing) {
  return [
    listing.title,
    listing.position,
    listing["Role Title"],
    listing.description,
    listing.description_snippet,
    listing.requirements,
    listing.notes,
    listing.tags,
  ]
    .flat(Infinity)
    .filter((value) => typeof value === "string")
    .join(" ")
    .replace(/<[^>]*>/g, " ")
    .replace(/&nbsp;/gi, " ")
    .replace(/\s+/g, " ")
    .toLowerCase();
}

export function scoreTrust(listing = {}) {
  let score = 50;
  const signals = [];
  const urls = getUrls(listing);
  const parsedUrls = urls.map((value) => ({ value, parsed: parseUrl(value) }));

  function addSignal(type, label, points) {
    score += points;
    signals.push({ type, label });
  }

  const atsMatch = parsedUrls.find(({ parsed }) =>
    parsed && ATS_HOSTS.some((host) => hostMatches(parsed.hostname.toLowerCase(), host)),
  );
  if (atsMatch) {
    addSignal("positive", `Direct application link hosted by ${atsMatch.parsed.hostname}`, 25);
  }

  const source = String(listing.source_platform || listing.source || "").toLowerCase();
  const boardMatch = parsedUrls.find(({ parsed }) =>
    parsed &&
    JOB_BOARD_HOSTS.some((host) => {
      if (!hostMatches(parsed.hostname.toLowerCase(), host)) return false;
      return host !== "linkedin.com" || /\/jobs(?:\/|$)/i.test(parsed.pathname);
    }),
  );
  const boardName = JOB_BOARD_HOSTS.find((host) =>
    source.includes(host.split(".")[0]),
  );
  if (boardMatch || boardName) {
    const label = boardMatch?.parsed.hostname || boardName;
    addSignal("positive", `Reputable job board or curated feed: ${label}`, 15);
  }

  const qualityStatus = String(
    listing.quality_status ?? listing.qualityStatus ?? listing["Quality Status"] ?? "",
  ).trim().toLowerCase();
  if (qualityStatus === "verified") {
    addSignal("positive", "Collector quality status is Verified", 15);
  } else if (qualityStatus === "review") {
    addSignal("warning", "Collector quality status is Review", -15);
  }

  const company = firstText(listing, ["company", "company_name", "companyName"]);
  const title = firstText(listing, ["title", "role_title", "roleTitle", "position"]);
  const companyIsNamed = !isGeneric(company, GENERIC_COMPANIES);
  const titleIsClear = !isGeneric(title, GENERIC_TITLES) && title.length >= 3;
  const hasHttpsUrl = parsedUrls.some(({ parsed }) => parsed?.protocol === "https:");

  if (hasHttpsUrl && companyIsNamed && titleIsClear) {
    addSignal("positive", "HTTPS application link, named company, and clear role title", 12);
  } else if (!titleIsClear) {
    addSignal("warning", "Role title is missing or unclear", -8);
  }

  const text = listingText(listing);
  for (const phrase of RED_FLAG_PHRASES) {
    if (text.includes(phrase)) {
      addSignal("risk", `Red-flag phrase detected: “${phrase}”`, -18);
    }
  }

  for (const { parsed } of parsedUrls) {
    if (!parsed) continue;
    const hostname = parsed.hostname.toLowerCase();
    const suspiciousHost = SUSPICIOUS_HOSTS.find((host) => hostMatches(hostname, host));
    const suspiciousFormsPath =
      hostname === "docs.google.com" && /^\/forms(?:\/|$)/i.test(parsed.pathname);

    if (suspiciousHost || suspiciousFormsPath) {
      addSignal("risk", `Suspicious application link host: ${hostname}`, -30);
    }
  }

  if (parsedUrls.some(({ parsed }) => parsed?.protocol === "http:")) {
    addSignal("warning", "Application link uses HTTP instead of HTTPS", -10);
  }

  if (!companyIsNamed) {
    addSignal("risk", "Company name is missing or generic", -20);
  }

  score = Math.max(0, Math.min(100, Math.round(score)));
  const tier = score >= 75 ? "High" : score >= 45 ? "Medium" : "Caution";
  return { score, tier, signals };
}

export function isEligibleForApplyQueue(listing, matchScore, trustResult) {
  const trustAllowsApplication = trustResult?.tier === "High" || trustResult?.tier === "Medium";
  const matchAllowsApplication =
    matchScore === null ||
    matchScore === undefined ||
    (Number.isFinite(matchScore) && matchScore >= 50);
  return Boolean(listing && trustAllowsApplication && matchAllowsApplication);
}
