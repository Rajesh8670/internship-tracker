import { useEffect, useState } from "react";
import { STORAGE_KEYS } from "../constants/appConstants.js";
import { getListingKey } from "../utils/listingUtils.js";

function readSavedStates() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEYS.listings) || "{}");
    return saved && typeof saved === "object" && !Array.isArray(saved) ? saved : {};
  } catch (error) {
    console.error("Could not read saved internship statuses:", error);
    return {};
  }
}

export default function useListingStatuses() {
  const [savedStates, setSavedStates] = useState(readSavedStates);
  const [undoAction, setUndoAction] = useState(null);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEYS.listings, JSON.stringify(savedStates));
    } catch (error) {
      console.error("Could not save internship tracking data:", error);
    }
  }, [savedStates]);

  useEffect(() => {
    if (!undoAction) return undefined;
    const timeoutId = window.setTimeout(() => setUndoAction(null), 5000);
    return () => window.clearTimeout(timeoutId);
  }, [undoAction]);

  const getStatus = (listing) =>
    savedStates[getListingKey(listing)]?.status || "Not Applied";
  const getSavedState = (listing) =>
    savedStates[getListingKey(listing)] || { status: "Not Applied", notes: "" };

  function updateListing(listing, changes) {
    const key = getListingKey(listing);
    setSavedStates((current) => {
      const existing = current[key] || { status: "Not Applied", notes: "" };
      return {
        ...current,
        [key]: {
          ...existing,
          ...changes,
          status: existing.status || "Not Applied",
        },
      };
    });
  }

  function changeListingStatus(listing, nextStatus) {
    const key = getListingKey(listing);
    const previous = savedStates[key] || { status: "Not Applied", notes: "" };
    const previousStatus = previous.status || "Not Applied";
    if (previousStatus === nextStatus) return;

    const previousAppliedDate = previous.appliedDate;
    const today = new Date().toISOString().slice(0, 10);
    setSavedStates((current) => {
      const existing = current[key] || { status: "Not Applied", notes: "" };
      const currentStatus = existing.status || "Not Applied";
      const updated = { ...existing, status: nextStatus };
      if (nextStatus === "Applied") {
        updated.appliedDate =
          currentStatus === "Applied" ? existing.appliedDate || today : today;
      } else {
        delete updated.appliedDate;
      }
      return { ...current, [key]: updated };
    });
    setUndoAction({
      key,
      listingTitle: listing.title || "Opportunity",
      previousStatus,
      previousAppliedDate,
      nextStatus,
    });
  }

  function undoStatusChange() {
    if (!undoAction) return;
    const action = undoAction;
    setSavedStates((current) => {
      const existing = current[action.key] || { status: "Not Applied", notes: "" };
      if ((existing.status || "Not Applied") !== action.nextStatus) return current;
      const restored = { ...existing, status: action.previousStatus };
      if (action.previousAppliedDate === undefined) {
        delete restored.appliedDate;
      } else {
        restored.appliedDate = action.previousAppliedDate;
      }
      return { ...current, [action.key]: restored };
    });
    setUndoAction(null);
  }

  return {
    savedStates,
    undoAction,
    getStatus,
    getSavedState,
    updateListing,
    changeListingStatus,
    undoStatusChange,
  };
}
