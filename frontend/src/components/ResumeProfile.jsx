import { useEffect, useRef, useState } from "react";
import { FileText, Plus, Sparkles, Upload, X } from "lucide-react";
import {
  canonicalizeSkill,
  detectResumeSkills,
  extractResumeText,
  getSkillCategory,
} from "../resumeUtils.js";

function formatTimestamp(value) {
  if (!value) return "Saved locally";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Saved locally";
  return `Added ${new Intl.DateTimeFormat("en", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date)}`;
}

export default function ResumeProfile({
  profile,
  onProfileChange,
  open: requestedOpen,
  onOpenChange,
}) {
  const [internalOpen, setInternalOpen] = useState(false);
  const isOpen = requestedOpen ?? internalOpen;
  const changeOpen = onOpenChange || setInternalOpen;
  const [isDragging, setIsDragging] = useState(false);
  const [isParsing, setIsParsing] = useState(false);
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState(null);
  const [newSkill, setNewSkill] = useState("");
  const fileInput = useRef(null);
  const skills = profile?.skills || [];

  useEffect(() => {
    if (!isOpen) return undefined;
    const onKeyDown = (event) => {
      if (event.key === "Escape") changeOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [isOpen, changeOpen]);

  useEffect(() => {
    if (!successMessage) return undefined;
    const timeoutId = window.setTimeout(() => setSuccessMessage(null), 4500);
    return () => window.clearTimeout(timeoutId);
  }, [successMessage]);

  async function processFile(file) {
    if (!file || isParsing) return;
    setError("");
    setSuccessMessage(null);
    setIsParsing(true);
    try {
      const text = await extractResumeText(file);
      const skills = detectResumeSkills(text);
      const uploadedAt = new Date().toISOString();
      onProfileChange({
        filename: file.name,
        skills,
        uploadedAt,
      });
      setNewSkill("");
      setSuccessMessage({
        text: `Resume updated: ${file.name} (${skills.length} skills detected)`,
      });
    } catch (parseError) {
      const detail =
        parseError instanceof Error ? parseError.message : "The resume could not be read.";
      setError(`${detail} Your previous resume profile was kept.`);
    } finally {
      setIsParsing(false);
      if (fileInput.current) fileInput.current.value = "";
    }
  }

  function addSkill(event) {
    event.preventDefault();
    const skill = canonicalizeSkill(newSkill);
    if (!skill || skills.some((existing) => existing.toLowerCase() === skill.toLowerCase())) {
      setNewSkill("");
      return;
    }
    onProfileChange({ ...profile, skills: [...skills, skill] });
    setNewSkill("");
  }

  function removeSkill(skillToRemove) {
    onProfileChange({
      ...profile,
      skills: skills.filter((skill) => skill !== skillToRemove),
    });
  }

  function clearProfile() {
    if (isParsing) return;
    onProfileChange(null);
    setError("");
    setSuccessMessage(null);
    setNewSkill("");
  }

  return (
    <>
      <button
        className={`resume-trigger ${profile ? "resume-trigger-active" : ""}`}
        type="button"
        onClick={() => changeOpen(true)}
        aria-haspopup="dialog"
        aria-label={profile ? `Resume profile, ${skills.length} skills` : "Set up resume profile"}
      >
        <FileText size={16} />
        <span>{profile ? `Resume · ${skills.length}` : "Resume profile"}</span>
      </button>

      {isOpen && (
        <div className="resume-backdrop" onMouseDown={() => changeOpen(false)}>
          <section
            className="resume-drawer"
            role="dialog"
            aria-modal="true"
            aria-labelledby="resume-title"
            onMouseDown={(event) => event.stopPropagation()}
          >
            <div className="resume-drawer-header">
              <div className="resume-drawer-title">
                <span className="resume-icon"><Sparkles size={17} /></span>
                <div>
                  <h2 id="resume-title">Resume profile</h2>
                  <p>Private, local resume parsing and job matching</p>
                </div>
              </div>
              <button
                className="icon-button"
                type="button"
                onClick={() => changeOpen(false)}
                aria-label="Close resume profile"
              >
                <X size={19} />
              </button>
            </div>

            <div className="resume-drawer-content">
              {profile && (
                <div className="resume-file-summary">
                  <span className="resume-file-icon"><FileText size={19} /></span>
                  <div className="resume-file-copy">
                    <strong title={profile.filename}>{profile.filename}</strong>
                    <span>{formatTimestamp(profile.uploadedAt)} · {skills.length} skills</span>
                  </div>
                  <button
                    className="resume-clear-button"
                    type="button"
                    onClick={clearProfile}
                    disabled={isParsing}
                  >
                    Clear Resume
                  </button>
                </div>
              )}

              <div
                className={`resume-dropzone ${isDragging ? "resume-dropzone-active" : ""} ${
                  isParsing ? "resume-dropzone-busy" : ""
                }`}
                onDragOver={(event) => {
                  event.preventDefault();
                  setIsDragging(true);
                }}
                onDragLeave={(event) => {
                  if (!event.currentTarget.contains(event.relatedTarget)) setIsDragging(false);
                }}
                onDrop={(event) => {
                  event.preventDefault();
                  setIsDragging(false);
                  processFile(event.dataTransfer.files[0]);
                }}
              >
                <span className="resume-upload-icon">
                  {isParsing ? <span className="loading-spinner" /> : <Upload size={19} />}
                </span>
                <strong>
                  {isParsing
                    ? "Reading resume locally…"
                    : isDragging
                      ? "Release to upload or replace your resume"
                      : profile
                        ? "Drop a file to replace your resume"
                        : "Drop your resume here"}
                </strong>
                <span>PDF, DOCX, TXT, or Markdown · processed in this browser only</span>
                <label
                  className={`resume-browse-button ${isParsing ? "resume-control-disabled" : ""}`}
                  htmlFor="resume-file-picker"
                  aria-disabled={isParsing}
                >
                  Upload / Replace Resume
                </label>
                <input
                  ref={fileInput}
                  id="resume-file-picker"
                  className="resume-file-input"
                  type="file"
                  accept=".pdf,.docx,.txt,.md,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain,text/markdown"
                  disabled={isParsing}
                  onChange={(event) => {
                    const selectedFile = event.currentTarget.files?.[0];
                    event.currentTarget.value = "";
                    void processFile(selectedFile);
                  }}
                />
              </div>

              <p className="resume-privacy-note">
                Your resume text is never uploaded or stored. Only the filename, detected skills,
                and profile timestamp are saved in this browser.
              </p>

              {successMessage && (
                <p className="resume-success" role="status" aria-live="polite">
                  {successMessage.text}
                </p>
              )}

              {error && <p className="resume-error" role="alert">{error}</p>}

              {profile && (
                <section className="resume-skills-section" aria-labelledby="resume-skills-title">
                  <div className="resume-skills-heading">
                    <div>
                      <h3 id="resume-skills-title">Detected skills</h3>
                      <p>Review these keywords and add or remove anything.</p>
                    </div>
                    <span className="resume-skill-count">{skills.length}</span>
                  </div>

                  {skills.length ? (
                    <div className="resume-skill-chips">
                      {skills.map((skill) => (
                        <button
                          className="resume-skill-chip"
                          key={skill}
                          type="button"
                          title={`${getSkillCategory(skill)} — remove skill`}
                          aria-label={`Remove ${skill}`}
                          onClick={() => removeSkill(skill)}
                        >
                          {skill}
                          <X size={13} />
                        </button>
                      ))}
                    </div>
                  ) : (
                    <p className="resume-no-skills">
                      No known skills were detected. Add a few below to enable useful matching.
                    </p>
                  )}

                  <form className="resume-add-skill" onSubmit={addSkill}>
                    <input
                      value={newSkill}
                      onChange={(event) => setNewSkill(event.target.value)}
                      placeholder="Add a skill or keyword"
                      aria-label="Add a skill or keyword"
                    />
                    <button type="submit" disabled={!newSkill.trim()} aria-label="Add skill">
                      <Plus size={16} />
                      Add
                    </button>
                  </form>
                </section>
              )}
            </div>
          </section>
        </div>
      )}
    </>
  );
}
