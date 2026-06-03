"use client";

import { Suspense, useState, useEffect } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Navbar from "@/components/Navbar";
import ScoreGauge from "@/components/ScoreGauge";
import RadarChart from "@/components/RadarChart";
import { getReport, downloadReportPdf } from "@/lib/api";
import { isAuthenticated } from "@/lib/auth";
import type { ResumeRecord } from "@/types";
import styles from "./page.module.css";

function ReportContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const id = searchParams.get("id");

  const [report, setReport] = useState<ResumeRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    if (!isAuthenticated()) { router.push("/login"); return; }
    if (!id) { setError("No report ID provided"); setLoading(false); return; }

    loadReport(parseInt(id));
  }, [id, router]);

  const loadReport = async (resumeId: number) => {
    try {
      const data = await getReport(resumeId);
      setReport(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load report");
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = async () => {
    if (!report) return;
    setDownloading(true);
    setError("");
    try {
      const blob = await downloadReportPdf(report.id);
      if (!blob || blob.size === 0) {
        setError("PDF generation returned empty. Please try again.");
        return;
      }
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${report.filename}_optimized.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error("Download failed:", err);
      setError(err instanceof Error ? err.message : "Failed to download PDF. Please try again.");
    } finally {
      setDownloading(false);
    }
  };

  if (loading) {
    return (
      <div className="container" style={{ textAlign: "center", paddingTop: "80px" }}>
        <div className="spinner spinner-lg" style={{ margin: "0 auto" }} />
        <p style={{ color: "var(--text-muted)", marginTop: "16px" }}>Loading report...</p>
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="container" style={{ textAlign: "center", paddingTop: "80px" }}>
        <div className="error-message" style={{ maxWidth: "400px", margin: "0 auto" }}>
          {error || "Report not found"}
        </div>
      </div>
    );
  }

  return (
    <div className="container">
      <div className={styles.header}>
        <div>
          <h1>Report: <span className="gradient-text">{report.filename}</span></h1>
          <p>{report.job_title || "No job title"} • Scored on {new Date(report.created_at).toLocaleDateString()}</p>
        </div>
        {report.rewrite_data && (
          <button
            className="btn btn-primary"
            onClick={handleDownload}
            disabled={downloading}
          >
            {downloading ? <span className="spinner" /> : "📄 Download PDF"}
          </button>
        )}
      </div>

      {report.overall_score && report.score_breakdown && (
        <div className={styles.scoreSection}>
          <div className={`glass-card ${styles.gaugeCard}`}>
            <ScoreGauge score={report.overall_score} />
          </div>
          <div className={`glass-card ${styles.radarCard}`}>
            <h3>Breakdown</h3>
            <RadarChart breakdown={report.score_breakdown} size={250} />
          </div>
        </div>
      )}

      {report.missing_keywords && report.missing_keywords.length > 0 && (
        <div className={`glass-card ${styles.section}`}>
          <h3>⚠️ Missing Keywords</h3>
          <div className={styles.keywords}>
            {report.missing_keywords.map((kw) => (
              <span key={kw} className={styles.keyword}>{kw}</span>
            ))}
          </div>
        </div>
      )}

      {report.suggestions && report.suggestions.length > 0 && (
        <div className={`glass-card ${styles.section}`}>
          <h3>💡 Suggestions</h3>
          <ul className={styles.suggestions}>
            {report.suggestions.map((s, i) => (
              <li key={i}>{s}</li>
            ))}
          </ul>
        </div>
      )}

      <div className={styles.actions}>
        <button className="btn btn-secondary" onClick={() => router.push("/dashboard")}>
          ← Back to Dashboard
        </button>
        <button className="btn btn-primary" onClick={() => router.push(`/rewrite?id=${report.id}`)}>
          ✨ Rewrite This Resume
        </button>
      </div>
    </div>
  );
}

export default function ReportPage() {
  return (
    <>
      <Navbar />
      <div className="page">
        <Suspense fallback={
          <div className="container" style={{ textAlign: "center", paddingTop: "80px" }}>
            <div className="spinner spinner-lg" style={{ margin: "0 auto" }} />
            <p style={{ color: "var(--text-muted)", marginTop: "16px" }}>Loading...</p>
          </div>
        }>
          <ReportContent />
        </Suspense>
      </div>
    </>
  );
}
