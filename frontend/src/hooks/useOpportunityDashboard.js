import { useEffect, useMemo, useState } from "react";
import { FILTER_DEFAULTS, SOURCE_GROUPS, STATUS_OPTIONS } from "../constants/appConstants.js";
import { scoreListingMatch } from "../resumeUtils.js";
import {
  AI_VERIFICATION_STORAGE_KEY,
  normalizeCompanyName,
  readCachedAiVerdicts,
} from "../utils/companyVerificationCache.js";
import { compareNewest, getListingKey, isIndiaLocation } from "../utils/listingUtils.js";
import { isEligibleForApplyQueue, scoreTrust } from "../utils/trustUtils.js";

export default function useOpportunityDashboard({ listings, savedStates, resumeProfile }) {
  const [activeStatus, setActiveStatus] = useState(FILTER_DEFAULTS.activeStatus);
  const [activeView, setActiveView] = useState(FILTER_DEFAULTS.activeView);
  const [search, setSearch] = useState(FILTER_DEFAULTS.search);
  const [sourceFilter, setSourceFilter] = useState(FILTER_DEFAULTS.sourceFilter);
  const [locationFilter, setLocationFilter] = useState(FILTER_DEFAULTS.locationFilter);
  const [qualityFilter, setQualityFilter] = useState(FILTER_DEFAULTS.qualityFilter);
  const [trustFilter, setTrustFilter] = useState(FILTER_DEFAULTS.trustFilter);
  const [hideCaution, setHideCaution] = useState(FILTER_DEFAULTS.hideCaution);
  const [sortBy, setSortBy] = useState(FILTER_DEFAULTS.sortBy);
  const [showStrongMatches, setShowStrongMatches] = useState(FILTER_DEFAULTS.showStrongMatches);
  const [aiVerdicts, setAiVerdicts] = useState(readCachedAiVerdicts);

  useEffect(() => {
    const refreshAiVerdicts = (event) => {
      if (event.key === AI_VERIFICATION_STORAGE_KEY) {
        setAiVerdicts(readCachedAiVerdicts());
      }
    };
    window.addEventListener("storage", refreshAiVerdicts);
    return () => window.removeEventListener("storage", refreshAiVerdicts);
  }, []);

  const getStatus = (listing) =>
    savedStates[getListingKey(listing)]?.status || "Not Applied";
  const getSavedState = (listing) =>
    savedStates[getListingKey(listing)] || { status: "Not Applied", notes: "" };

  const counts = useMemo(() => {
    const result = Object.fromEntries(STATUS_OPTIONS.map((status) => [status, 0]));
    for (const listing of listings) result[getStatus(listing)] += 1;
    return result;
  }, [listings, savedStates]);

  const sourceOptions = useMemo(
    () =>
      [...new Set(listings.map((listing) => listing.source_platform).filter(Boolean))].sort(),
    [listings],
  );
  const locationOptions = useMemo(
    () =>
      [...new Set(listings.map((listing) => listing.location).filter(Boolean))].sort(),
    [listings],
  );

  const sourceCounts = useMemo(() => {
    const remainder = [...listings];
    return SOURCE_GROUPS.map((group) => {
      const matches = remainder.filter((listing) =>
        group.match.test(listing.source_platform || ""),
      );
      for (const listing of matches) remainder.splice(remainder.indexOf(listing), 1);
      return { ...group, count: matches.length };
    }).concat([{ label: "Other sources", color: "slate", count: remainder.length }]);
  }, [listings]);

  const matchByListing = useMemo(() => {
    if (!resumeProfile) return new Map();
    return new Map(
      listings.map((listing) => [
        listing,
        scoreListingMatch(listing, resumeProfile.skills),
      ]),
    );
  }, [listings, resumeProfile]);

  const trustByListing = useMemo(
    () =>
      new Map(
        listings.map((listing) => [
          listing,
          scoreTrust({ ...listing, notes: getSavedState(listing).notes }),
        ]),
      ),
    [listings, savedStates],
  );

  const highTrustCount = useMemo(
    () => [...trustByListing.values()].filter((result) => result.tier === "High").length,
    [trustByListing],
  );

  const readyToApplyListings = useMemo(
    () =>
      listings.filter((listing) => {
        const status = getStatus(listing);
        if (status !== "Not Applied" && status !== "Saved") return false;
        if (aiVerdicts[normalizeCompanyName(listing.company)] === "Avoid") return false;

        const matchScore = resumeProfile
          ? matchByListing.get(listing)?.score ?? 0
          : null;
        return isEligibleForApplyQueue(
          listing,
          matchScore,
          trustByListing.get(listing),
        );
      }),
    [listings, savedStates, aiVerdicts, resumeProfile, matchByListing, trustByListing],
  );

  const readyListingSet = useMemo(
    () => new Set(readyToApplyListings),
    [readyToApplyListings],
  );

  const visibleListings = useMemo(() => {
    const query = search.trim().toLowerCase();
    return listings.filter((listing) => {
      if (activeView === "queue") {
        if (!readyListingSet.has(listing)) return false;
      } else if (getStatus(listing) !== activeStatus) {
        return false;
      }
      if (sourceFilter && listing.source_platform !== sourceFilter) return false;
      if (qualityFilter && (listing.quality_status || "Verified") !== qualityFilter) return false;
      const trustTier = trustByListing.get(listing)?.tier;
      if (hideCaution && trustTier === "Caution") return false;
      if (trustFilter === "high" && trustTier !== "High") return false;
      if (trustFilter === "medium-plus" && trustTier === "Caution") return false;
      if (trustFilter === "caution" && trustTier !== "Caution") return false;
      if (
        resumeProfile &&
        showStrongMatches &&
        (matchByListing.get(listing)?.score || 0) < 50
      ) {
        return false;
      }
      if (locationFilter === "Remote") {
        if (
          !/remote/i.test(listing.work_mode || "") &&
          !/remote/i.test(listing.location || "")
        ) {
          return false;
        }
      } else if (locationFilter === "India" && !isIndiaLocation(listing.location)) {
        return false;
      } else if (
        locationFilter &&
        locationFilter !== "India" &&
        !(listing.location || "").toLowerCase().includes(locationFilter.toLowerCase())
      ) {
        return false;
      }
      if (query) {
        const searchable = [
          listing.title,
          listing.company,
          listing.location,
          listing.source_platform,
          listing.description_snippet,
          ...(Array.isArray(listing.required_skills) ? listing.required_skills : []),
        ]
          .join(" ")
          .toLowerCase();
        if (!searchable.includes(query)) return false;
      }
      return true;
    });
  }, [
    listings,
    activeView,
    activeStatus,
    readyListingSet,
    sourceFilter,
    qualityFilter,
    trustFilter,
    hideCaution,
    locationFilter,
    search,
    savedStates,
    resumeProfile,
    showStrongMatches,
    matchByListing,
    trustByListing,
  ]);

  const sortedListings = useMemo(() => {
    const sorted = [...visibleListings];

    if (activeView === "queue") {
      sorted.sort((left, right) => {
        const leftAiGenuine =
          aiVerdicts[normalizeCompanyName(left.company)] === "Genuine";
        const rightAiGenuine =
          aiVerdicts[normalizeCompanyName(right.company)] === "Genuine";
        if (leftAiGenuine !== rightAiGenuine) return leftAiGenuine ? -1 : 1;

        const leftMatch = matchByListing.get(left)?.score || 0;
        const rightMatch = matchByListing.get(right)?.score || 0;
        const leftTrust = trustByListing.get(left)?.score || 0;
        const rightTrust = trustByListing.get(right)?.score || 0;
        return (
          rightMatch + rightTrust - (leftMatch + leftTrust) ||
          rightMatch - leftMatch ||
          compareNewest(left, right)
        );
      });
    } else if (sortBy === "best-match") {
      sorted.sort(
        (left, right) =>
          (matchByListing.get(right)?.score || 0) -
            (matchByListing.get(left)?.score || 0) ||
          compareNewest(left, right),
      );
    } else if (sortBy === "best-match-trust") {
      sorted.sort((left, right) => {
        const leftMatch = matchByListing.get(left)?.score || 0;
        const rightMatch = matchByListing.get(right)?.score || 0;
        const leftTrust = trustByListing.get(left)?.score || 0;
        const rightTrust = trustByListing.get(right)?.score || 0;
        return (
          rightMatch + rightTrust - (leftMatch + leftTrust) ||
          rightMatch - leftMatch ||
          compareNewest(left, right)
        );
      });
    } else if (sortBy === "company") {
      sorted.sort(
        (left, right) =>
          String(left.company || "").localeCompare(String(right.company || ""), undefined, {
            sensitivity: "base",
          }) || compareNewest(left, right),
      );
    } else {
      sorted.sort(compareNewest);
    }
    return sorted;
  }, [visibleListings, activeView, sortBy, matchByListing, trustByListing, aiVerdicts]);

  function updateAiVerdict(companyKey, verdict) {
    setAiVerdicts((current) => ({ ...current, [companyKey]: verdict }));
  }

  function resetMatchControls() {
    setSortBy(FILTER_DEFAULTS.sortBy);
    setShowStrongMatches(FILTER_DEFAULTS.showStrongMatches);
  }

  function clearFilters() {
    setSearch("");
    setSourceFilter("");
    setLocationFilter("");
    setQualityFilter("");
    setTrustFilter("");
    setHideCaution(false);
  }

  const remoteCount = listings.filter(
    (listing) =>
      /remote/i.test(listing.work_mode || "") || /remote/i.test(listing.location || ""),
  ).length;
  const indiaCount = listings.filter((listing) => isIndiaLocation(listing.location)).length;

  return {
    activeStatus,
    setActiveStatus,
    activeView,
    setActiveView,
    search,
    setSearch,
    sourceFilter,
    setSourceFilter,
    locationFilter,
    setLocationFilter,
    qualityFilter,
    setQualityFilter,
    trustFilter,
    setTrustFilter,
    hideCaution,
    setHideCaution,
    sortBy,
    setSortBy,
    showStrongMatches,
    setShowStrongMatches,
    aiVerdicts,
    updateAiVerdict,
    counts,
    sourceOptions,
    locationOptions,
    sourceCounts,
    matchByListing,
    trustByListing,
    highTrustCount,
    readyToApplyListings,
    visibleListings,
    sortedListings,
    remoteCount,
    indiaCount,
    resetMatchControls,
    clearFilters,
  };
}
