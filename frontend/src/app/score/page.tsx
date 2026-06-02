"use client";

import { useState, useRef, useEffect } from "react";
import { useRouter } from "next/navigation";
import Navbar from "@/components/Navbar";
import ScoreGauge from "@/components/ScoreGauge";
import RadarChart from "@/components/RadarChart";
import { scoreResume } from "@/lib/api";
import { isAuthenticated } from "@/lib/auth";
import type { ScoreResponse } from "@/types";
import styles from "./page.module.css";

export default function ScorePage() {
  const router = useRouter();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [jobTitle, setJobTitle] = useState("");
  const [jobDescription, setJobDescription] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<ScoreResponse | null>(null);
  const [dragOver, setDragOver] = useState(false);

  useEffect(() => {
    if (!isAuthenticated()) router.push("/login");
  }, [router]);

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const droppedFile = e.dataTransfer.files[0];
    if (droppedFile) setFile(droppedFile);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) { setError("Please upload a resume"); return; }
    if (jobDescription.length < 10) { setError("Job description too short"); return; }

    setError("");
    setLoading(true);
    setResult(null);

    try {
      const data = await scoreResume(file, jobDescription, jobTitle || undefined);
      setResult(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Scoring failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <Navbar />
      <div className="page">
        <div className="container">
          <div className={styles.header}>
            <h1>Score Your <span className="gradient-text">Resume</span></h1>
            <p>Upload your resume and paste a job description to get your ATS compatibility score</p>
          </div>

          {!result ? (
            <form onSubmit={handleSubmit} className={styles.scoreForm}>
              {/* File Upload */}
              <div
                className={`upload-zone ${dragOver ? "dragover" : ""} ${file ? "has-file" : ""}`}
                onClick={() => fileInputRef.current?.click()}
                onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
                onDragLeave={() => setDragOver(false)}
                onDrop={handleDrop}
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
                      {(file.size / 1024).toFixed(1)} KB — Click to change
                    </div>
                  </div>
                ) : (
                  <div>
                    <div style={{ fontSize: "2.5rem", marginBottom: "12px" }}>📄</div>
                    <div style={{ fontWeight: 600, marginBottom: "4px" }}>Drop your resume here</div>
                    <div style={{ fontSize: "0.813rem", color: "var(--text-muted)" }}>
                      PDF, DOCX, or TXT — Max 10MB
                    </div>
                  </div>
                )}
              </div>

              {/* Job Title (optional) */}
              <div className="input-group">
                <label htmlFor="jobTitle">Job Title (Optional)</label>
                <input
                  id="jobTitle"
                  className="input"
                  placeholder="e.g. Senior Frontend Developer"
                  value={jobTitle}
                  onChange={(e) => setJobTitle(e.target.value)}
                />
              </div>

              {/* Job Description */}
              <div className="input-group">
                <label htmlFor="jd">Job Description *</label>
                <textarea
                  id="jd"
                  className="input"
                  placeholder="Paste the full job description here..."
                  value={jobDescription}
                  onChange={(e) => setJobDescription(e.target.value)}
                  rows={8}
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
                    Analyzing with AI...
                  </>
                ) : (
                  "🎯 Score My Resume"
                )}
              </button>
            </form>
          ) : (
            <div className={styles.results}>
              {/* Score Overview */}
              <div className={styles.scoreOverview}>
                <div className={`glass-card ${styles.gaugeCard}`}>
                  <ScoreGauge score={result.overall_score} />
                </div>
                <div className={`glass-card ${styles.radarCard}`}>
                  <h3>Score Breakdown</h3>
                  <RadarChart breakdown={result.breakdown} />
                </div>
              </div>

              {/* Breakdown Bars */}
              <div className={`glass-card ${styles.breakdownCard}`}>
                <h3>Category Scores</h3>
                <div className={styles.breakdownList}>
                  {[
                    { label: "Keyword Match", value: result.breakdown.keyword_match, icon: "🔑" },
                    { label: "Skills Coverage", value: result.breakdown.skills_gap, icon: "💡" },
                    { label: "Experience Relevance", value: result.breakdown.experience_relevance, icon: "💼" },
                    { label: "Formatting", value: result.breakdown.formatting_score, icon: "📐" },
                    { label: "Impact Language", value: result.breakdown.impact_language, icon: "🚀" },
                  ].map((item) => (
                    <div key={item.label} className={styles.breakdownItem}>
                      <div className={styles.breakdownHeader}>
                        <span>{item.icon} {item.label}</span>
                        <span style={{
                          color: item.value >= 80 ? "var(--success)" :
                                 item.value >= 60 ? "var(--info)" :
                                 item.value >= 40 ? "var(--warning)" : "var(--error)",
                          fontWeight: 700,
                        }}>
                          {Math.round(item.value)}%
                        </span>
                      </div>
                      <div className={styles.barTrack}>
                        <div
                          className={styles.barFill}
                          style={{
                            width: `${item.value}%`,
                            background: item.value >= 80 ? "var(--success)" :
                                       item.value >= 60 ? "var(--info)" :
                                       item.value >= 40 ? "var(--warning)" : "var(--error)",
                          }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Missing Keywords & Suggestions */}
              <div className={styles.insightsGrid}>
                <div className="glass-card">
                  <h3>⚠️ Missing Keywords</h3>
                  <div className={styles.keywordList}>
                    {result.missing_keywords.length > 0 ? (
                      result.missing_keywords.map((kw) => (
                        <span key={kw} className={styles.keywordTag}>{kw}</span>
                      ))
                    ) : (
                      <p style={{ color: "var(--success)" }}>No major keywords missing! 🎉</p>
                    )}
                  </div>
                </div>

                <div className="glass-card">
                  <h3>💡 Suggestions</h3>
                  <ul className={styles.suggestionList}>
                    {result.suggestions.map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Actions */}
              <div className={styles.resultActions}>
                <button
                  className="btn btn-primary btn-lg"
                  onClick={() => router.push(`/rewrite?id=${result.resume_id}`)}
                >
                  ✨ Rewrite My Resume
                </button>
                <button
                  className="btn btn-secondary btn-lg"
                  onClick={() => { setResult(null); setFile(null); setJobDescription(""); }}
                >
                  Score Another
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </>
  );
}
