"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import Navbar from "@/components/Navbar";
import ScoreGauge from "@/components/ScoreGauge";
import { getResumeHistory } from "@/lib/api";
import { isAuthenticated, getUser } from "@/lib/auth";
import type { ResumeRecord } from "@/types";
import styles from "./page.module.css";

export default function DashboardPage() {
  const router = useRouter();
  const [resumes, setResumes] = useState<ResumeRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [userName, setUserName] = useState("");
  const [authChecked, setAuthChecked] = useState(false);

  useEffect(() => {
    if (!isAuthenticated()) {
      router.replace("/login");
      return;
    }
    setAuthChecked(true);
    const user = getUser();
    if (user) setUserName(user.full_name);

    loadHistory();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const loadHistory = async () => {
    try {
      const data = await getResumeHistory(1, 20);
      setResumes(data.resumes);
    } catch (err) {
      console.error("Failed to load history:", err);
    } finally {
      setLoading(false);
    }
  };

  if (!authChecked) {
    return null;
  }

  const avgScore = resumes.length > 0
    ? Math.round(resumes.filter(r => r.overall_score).reduce((sum, r) => sum + (r.overall_score || 0), 0) / resumes.filter(r => r.overall_score).length)
    : 0;

  const getScoreBadge = (score: number | null) => {
    if (!score) return "badge badge-info";
    if (score >= 80) return "badge badge-success";
    if (score >= 60) return "badge badge-info";
    if (score >= 40) return "badge badge-warning";
    return "badge badge-error";
  };

  return (
    <>
      <Navbar />
      <div className="page">
        <div className="container">
          {/* Header */}
          <div className={styles.header}>
            <div>
              <h1>Welcome back, <span className="gradient-text">{userName.split(" ")[0]}</span></h1>
              <p className={styles.subtitle}>Track your resume scores and optimize for more interviews</p>
            </div>
            <div className={styles.headerActions}>
              <Link href="/score" className="btn btn-primary">+ New Score</Link>
              <Link href="/rewrite" className="btn btn-secondary">✨ Rewrite</Link>
            </div>
          </div>

          {/* Stats Cards */}
          <div className={styles.statsGrid}>
            <div className="glass-card">
              <div className={styles.statLabel}>Total Resumes</div>
              <div className={styles.statValue}>{resumes.length}</div>
            </div>
            <div className="glass-card">
              <div className={styles.statLabel}>Average Score</div>
              <div className={styles.statValue}>{avgScore || "—"}</div>
            </div>
            <div className="glass-card">
              <div className={styles.statLabel}>Best Score</div>
              <div className={styles.statValue} style={{ color: "var(--success)" }}>
                {resumes.length > 0
                  ? Math.max(...resumes.filter(r => r.overall_score).map(r => r.overall_score || 0))
                  : "—"}
              </div>
            </div>
            <div className="glass-card">
              <div className={styles.statLabel}>Rewrites Done</div>
              <div className={styles.statValue}>
                {resumes.filter(r => r.rewrite_data).length}
              </div>
            </div>
          </div>

          {/* Recent Scores */}
          <div className={styles.section}>
            <h3 className={styles.sectionTitle}>Recent Scores</h3>

            {loading ? (
              <div className={styles.loadingState}>
                <div className="spinner spinner-lg" />
                <p>Loading your history...</p>
              </div>
            ) : resumes.length === 0 ? (
              <div className={styles.emptyState}>
                <div className={styles.emptyIcon}>📄</div>
                <h3>No resumes scored yet</h3>
                <p>Upload your first resume and score it against a job description</p>
                <Link href="/score" className="btn btn-primary">Score My Resume</Link>
              </div>
            ) : (
              <div className="table-container">
                <table>
                  <thead>
                    <tr>
                      <th>File</th>
                      <th>Job Title</th>
                      <th>Score</th>
                      <th>Missing Keywords</th>
                      <th>Date</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {resumes.map((resume) => (
                      <tr key={resume.id}>
                        <td style={{ fontWeight: 500 }}>{resume.filename}</td>
                        <td style={{ color: "var(--text-secondary)" }}>
                          {resume.job_title || "—"}
                        </td>
                        <td>
                          <span className={getScoreBadge(resume.overall_score)}>
                            {resume.overall_score ? `${Math.round(resume.overall_score)}%` : "Pending"}
                          </span>
                        </td>
                        <td style={{ color: "var(--text-muted)", fontSize: "0.813rem" }}>
                          {resume.missing_keywords?.slice(0, 3).join(", ") || "—"}
                        </td>
                        <td style={{ color: "var(--text-muted)", fontSize: "0.813rem" }}>
                          {new Date(resume.created_at).toLocaleDateString()}
                        </td>
                        <td>
                          <Link
                            href={`/report?id=${resume.id}`}
                            className="btn btn-ghost"
                            style={{ padding: "4px 12px", fontSize: "0.75rem" }}
                          >
                            View Report
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      </div>
    </>
  );
}
