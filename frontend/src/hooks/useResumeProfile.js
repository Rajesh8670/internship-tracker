import { useEffect, useState } from "react";
import { STORAGE_KEYS } from "../constants/appConstants.js";

function readResumeProfile() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEYS.resume) || "null");
    if (
      !saved ||
      typeof saved.filename !== "string" ||
      !Array.isArray(saved.skills) ||
      typeof saved.uploadedAt !== "string"
    ) {
      return null;
    }
    return {
      filename: saved.filename,
      skills: saved.skills.filter((skill) => typeof skill === "string"),
      uploadedAt: saved.uploadedAt,
    };
  } catch (error) {
    console.error("Could not read the saved resume profile:", error);
    return null;
  }
}

export default function useResumeProfile() {
  const [resumeProfile, setResumeProfile] = useState(readResumeProfile);

  useEffect(() => {
    try {
      if (resumeProfile) {
        localStorage.setItem(STORAGE_KEYS.resume, JSON.stringify(resumeProfile));
      } else {
        localStorage.removeItem(STORAGE_KEYS.resume);
      }
    } catch (error) {
      console.error("Could not save the resume profile:", error);
    }
  }, [resumeProfile]);

  return { resumeProfile, setResumeProfile };
}
