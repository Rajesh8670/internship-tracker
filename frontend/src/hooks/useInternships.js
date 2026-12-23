import { useEffect, useState } from "react";
import { DATA_URL } from "../constants/appConstants.js";
import { isDataset } from "../utils/listingUtils.js";

export default function useInternships() {
  const [listings, setListings] = useState([]);
  const [updatedAt, setUpdatedAt] = useState("");
  const [dataSource, setDataSource] = useState("live");
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");

  useEffect(() => {
    let cancelled = false;

    async function loadListings() {
      setLoading(true);
      setLoadError("");

      try {
        const response = await fetch(DATA_URL, { cache: "no-store" });
        if (!response.ok) throw new Error(`Live feed returned HTTP ${response.status}`);
        const payload = await response.json();
        if (!isDataset(payload)) throw new Error("Live feed has an unexpected data format");
        if (cancelled) return;
        setListings(payload.internships);
        setUpdatedAt(payload.updated_at || "");
        setDataSource("live");
      } catch (liveError) {
        try {
          const localUrl = `${import.meta.env.BASE_URL}internships.json`;
          const localResponse = await fetch(localUrl, { cache: "no-store" });
          if (!localResponse.ok) {
            throw new Error(`Local dataset returned HTTP ${localResponse.status}`);
          }
          const payload = await localResponse.json();
          if (!isDataset(payload)) throw new Error("Local dataset has an unexpected data format");
          if (cancelled) return;
          setListings(payload.internships);
          setUpdatedAt(payload.updated_at || "");
          setDataSource("local");
        } catch (localError) {
          if (cancelled) return;
          setLoadError(
            `Could not load internship data. Live feed: ${liveError.message}. Local fallback: ${localError.message}.`,
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    loadListings();
    return () => {
      cancelled = true;
    };
  }, []);

  return { listings, updatedAt, dataSource, loading, loadError };
}
