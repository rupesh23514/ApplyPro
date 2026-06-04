"use client";

import { Suspense, useState, useRef, useEffect } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Navbar from "@/components/Navbar";
import { rewriteResume, downloadReportPdf } from "@/lib/api";
import { isAuthenticated } from "@/lib/auth";
import type { RewriteResponse } from "@/types";
import styles from "./page.module.css";

function RewriteContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const resumeId = searchParams.get("id");
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [file, setFile] = useState<File | null>(null);
  const [jobDescription, setJobDescription] = useState("");
  const [jobTitle, setJobTitle] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<RewriteResponse | null>(null);
  const [activeTab, setActiveTab] = useState("summary");
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    if (!isAuthenticated()) router.push("/login");
  }, [router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) { setError("Please upload a resume"); return; }
    if (jobDescription.length < 10) { setError("Job description too short"); return; }

    setError("");
    setLoading(true);

    try {
      const data = await rewriteResume(
        file, jobDescription,
        jobTitle || undefined,
        resumeId ? parseInt(resumeId) : undefined
      );
      setResult(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Rewrite failed");
    } finally {
      setLoading(false);
    }
  };

  const handleDownloadPdf = async () => {
    if (!result) return;
    setDownloading(true);
    setError("");
    try {
      const blob = await downloadReportPdf(result.resume_id);
      if (!blob || blob.size === 0) {
        setError("PDF generation returned empty. Please try again.");
        return;
      }
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "optimized_resume.pdf";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error("Download failed:", err);
      setError(err instanceof Error ? err.message : "Failed to download PDF. Please try again.");
    } finally {
      setDownloading(false);
    }
  };

  const tabs = ["summary", "skills", "experience", "education"];

  return (
    <>
      <Navbar />
      <div className="page">
        <div className="container">
          <div className={styles.header}>
            <h1>AI <span className="gradient-text">Rewrite</span></h1>
            <p>Let AI optimize your resume sections for maximum ATS compatibility</p>
          </div>

          {!result ? (
            <form onSubmit={handleSubmit} className={styles.rewriteForm}>
              <div
                className={`upload-zone ${file ? "has-file" : ""}`}
                onClick={() => fileInputRef.current?.click()}
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf,.docx,.doc,.txt"
                  style={{ display: "none" }}
                  onChange={(e) => setFile(e.target.files?.[0] || null)}
                />
                {file ? (
                  <div>
                    <div style={{ fontSize: "2rem", marginBottom: "8px" }}>✅</div>
                    <div style={{ fontWeight: 600 }}>{file.name}</div>
                    <div style={{ fontSize: "0.813rem", color: "var(--text-muted)", marginTop: "4px" }}>
                      Click to change
                    </div>
                  </div>
                ) : (
                  <div>
                    <div style={{ fontSize: "2.5rem", marginBottom: "12px" }}>📄</div>
                    <div style={{ fontWeight: 600 }}>Upload your resume</div>
                    <div style={{ fontSize: "0.813rem", color: "var(--text-muted)" }}>PDF, DOCX, or TXT</div>
                  </div>
                )}
              </div>

              <div className="input-group">
                <label>Job Title (Optional)</label>
                <input
                  className="input"
                  placeholder="e.g. Full Stack Developer"
                  value={jobTitle}
                  onChange={(e) => setJobTitle(e.target.value)}
                />
              </div>

              <div className="input-group">
                <label>Job Description *</label>
                <textarea
                  className="input"
                  placeholder="Paste the job description..."
                  value={jobDescription}
                  onChange={(e) => setJobDescription(e.target.value)}
                  rows={6}
                  required
                />
              </div>

              {error && <div className="error-message">{error}</div>}

              <button
                type="submit"
                className="btn btn-primary btn-lg"
                disabled={loading || !file}
                style={{ width: "100%" }}
              >
                {loading ? (
                  <>
                    <span className="spinner" />
                    AI is rewriting...
                  </>
                ) : "✨ Rewrite My Resume"}
              </button>
            </form>
          ) : (
            <div className={styles.results}>
              {/* Score Used */}
              <div className={`glass-card ${styles.scoreUsed}`}>
                <span>Score used for rewriting:</span>
                <span className="badge badge-info">
                  {Math.round(result.score_used.overall_score)}% ATS Match
                </span>
                {result.score_used.missing_keywords.length > 0 && (
                  <span style={{ color: "var(--text-muted)", fontSize: "0.813rem" }}>
                    • {result.score_used.missing_keywords.length} keywords injected
                  </span>
                )}
              </div>

              {/* Tab Navigation */}
              <div className={styles.tabs}>
                {tabs.map((tab) => (
                  <button
                    key={tab}
                    className={`${styles.tab} ${activeTab === tab ? styles.activeTab : ""}`}
                    onClick={() => setActiveTab(tab)}
                  >
                    {tab.charAt(0).toUpperCase() + tab.slice(1)}
                  </button>
                ))}
              </div>

              {/* Diff View */}
              <div className="diff-container">
                <div className="diff-side diff-original">
                  <div className="diff-label">❌ Original</div>
                  <div>
                    {activeTab === "summary" && (
                      <p>{result.rewrite_data.summary?.original || "No summary found"}</p>
                    )}
                    {activeTab === "skills" && (
                      <p>{Array.isArray(result.rewrite_data.skills?.original) 
                        ? result.rewrite_data.skills.original.join(", ")
                        : result.rewrite_data.skills?.original || "No skills found"}</p>
                    )}
                    {activeTab === "experience" && (
                      <div>
                        {result.rewrite_data.experience?.map((exp, i) => (
                          <p key={i} style={{ marginBottom: "12px" }}>{exp.original}</p>
                        )) || <p>No experience found</p>}
                      </div>
                    )}
                    {activeTab === "education" && (
                      <p>{result.rewrite_data.education?.original || "No education found"}</p>
                    )}
                  </div>
                </div>

                <div className="diff-side diff-rewritten">
                  <div className="diff-label">✅ Optimized</div>
                  <div>
                    {activeTab === "summary" && (
                      <p>{result.rewrite_data.summary?.rewritten || "—"}</p>
                    )}
                    {activeTab === "skills" && (
                      <div>
                        <p>{Array.isArray(result.rewrite_data.skills?.rewritten)
                          ? result.rewrite_data.skills.rewritten.join(", ")
                          : result.rewrite_data.skills?.rewritten || "—"}</p>
                        {result.rewrite_data.skills?.added && result.rewrite_data.skills.added.length > 0 && (
                          <div style={{ marginTop: "12px" }}>
                            <span style={{ fontSize: "0.75rem", color: "var(--success)", fontWeight: 600 }}>
                              + Added: {result.rewrite_data.skills.added.join(", ")}
                            </span>
                          </div>
                        )}
                      </div>
                    )}
                    {activeTab === "experience" && (
                      <div>
                        {result.rewrite_data.experience?.map((exp, i) => (
                          <p key={i} style={{ marginBottom: "12px" }}>{exp.rewritten}</p>
                        )) || <p>—</p>}
                      </div>
                    )}
                    {activeTab === "education" && (
                      <p>{result.rewrite_data.education?.rewritten || "—"}</p>
                    )}
                  </div>
                </div>
              </div>

              {/* Changes Made */}
              {result.changes_made && result.changes_made.length > 0 && (
                <div className={`glass-card ${styles.changesMade}`}>
                  <h3 style={{ fontSize: "0.938rem", fontWeight: 700, marginBottom: "12px", color: "var(--text-primary)" }}>
                    🔄 Changes Made
                  </h3>
                  <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
                    {result.changes_made.map((change, i) => (
                      <li
                        key={i}
                        style={{
                          fontSize: "0.813rem",
                          color: "var(--text-secondary)",
                          padding: "6px 0",
                          borderBottom: i < result.changes_made.length - 1 ? "1px solid rgba(255,255,255,0.06)" : "none",
                          display: "flex",
                          alignItems: "flex-start",
                          gap: "8px",
                        }}
                      >
                        <span style={{ color: "var(--success)", flexShrink: 0 }}>✓</span>
                        {change}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Actions */}
              <div className={styles.resultActions}>
                <button
                  className="btn btn-primary btn-lg"
                  onClick={handleDownloadPdf}
                  disabled={downloading}
                >
                  {downloading ? (
                    <><span className="spinner" /> Generating PDF...</>
                  ) : "📄 Download PDF"}
                </button>
                <button
                  className="btn btn-secondary btn-lg"
                  onClick={() => { setResult(null); setFile(null); }}
                >
                  Rewrite Another
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </>
  );
}

export default function RewritePage() {
  return (
    <Suspense fallback={
      <>
        <Navbar />
        <div className="page">
          <div className="container" style={{ textAlign: "center", paddingTop: "80px" }}>
            <div className="spinner spinner-lg" style={{ margin: "0 auto" }} />
            <p style={{ color: "var(--text-muted)", marginTop: "16px" }}>Loading...</p>
          </div>
        </div>
      </>
    }>
      <RewriteContent />
    </Suspense>
  );
}
