"use client";

import Link from "next/link";
import Navbar from "@/components/Navbar";
import styles from "./page.module.css";

const features = [
  {
    icon: "🎯",
    title: "ATS Score Analysis",
    description: "Get a detailed 0-100 score with 5-category breakdown showing exactly how your resume matches the job description.",
  },
  {
    icon: "🔍",
    title: "Missing Keywords",
    description: "Discover critical keywords from the job description that are missing from your resume — the #1 reason ATS reject resumes.",
  },
  {
    icon: "✨",
    title: "AI-Powered Rewrite",
    description: "Mistral AI rewrites your resume sections with natural keyword injection, stronger action verbs, and quantified results.",
  },
  {
    icon: "📊",
    title: "Radar Breakdown",
    description: "Visualize your score across Keywords, Skills, Experience, Formatting, and Impact Language with an interactive radar chart.",
  },
  {
    icon: "📄",
    title: "PDF Export",
    description: "Download your optimized resume as a professional, ATS-friendly PDF ready to submit to any job application.",
  },
  {
    icon: "🏆",
    title: "Job Match Ranking",
    description: "Compare your resume against multiple job descriptions and find which roles you're the best fit for.",
  },
];

const stats = [
  { value: "75%", label: "of resumes are rejected by ATS" },
  { value: "5-cat", label: "score breakdown analysis" },
  { value: "$0", label: "monthly hosting cost" },
  { value: "AI", label: "powered by Mistral 7B" },
];

export default function HomePage() {
  return (
    <>
      <Navbar />
      <main>
        {/* Hero Section */}
        <section className={styles.hero}>
          <div className="container">
            <div className={styles.heroContent}>
              <div className={`${styles.heroBadge} animate-fade-in-up`}>
                <span>⚡</span> AI-Powered Resume Optimization
              </div>
              <h1 className={`${styles.heroTitle} animate-fade-in-up stagger-1`}>
                Stop Getting <span className="gradient-text">Rejected</span> by ATS
              </h1>
              <p className={`${styles.heroSubtitle} animate-fade-in-up stagger-2`}>
                Score your resume against any job description, discover missing keywords,
                and let AI rewrite it for maximum ATS compatibility — all in seconds.
              </p>
              <div className={`${styles.heroCta} animate-fade-in-up stagger-3`}>
                <Link href="/register" className="btn btn-primary btn-lg">
                  Start Free →
                </Link>
                <Link href="/login" className="btn btn-secondary btn-lg">
                  Login
                </Link>
              </div>
            </div>

            {/* Score Preview */}
            <div className={`${styles.heroPreview} animate-fade-in-up stagger-4`}>
              <div className={styles.previewCard}>
                <div className={styles.previewHeader}>
                  <span className={styles.previewDot} style={{ background: "#ef4444" }} />
                  <span className={styles.previewDot} style={{ background: "#f59e0b" }} />
                  <span className={styles.previewDot} style={{ background: "#10b981" }} />
                  <span className={styles.previewTitle}>ATS Score Results</span>
                </div>
                <div className={styles.previewBody}>
                  <div className={styles.previewScore}>
                    <div className={styles.previewScoreRing}>
                      <svg width="120" height="120">
                        <circle cx="60" cy="60" r="50" fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="8" />
                        <circle
                          cx="60" cy="60" r="50" fill="none" stroke="url(#heroGrad)" strokeWidth="8"
                          strokeLinecap="round" strokeDasharray="314" strokeDashoffset="75"
                          style={{ transform: "rotate(-90deg)", transformOrigin: "center" }}
                        />
                        <defs>
                          <linearGradient id="heroGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                            <stop offset="0%" stopColor="#7c3aed" />
                            <stop offset="100%" stopColor="#06b6d4" />
                          </linearGradient>
                        </defs>
                      </svg>
                      <span className={styles.previewScoreNum}>76</span>
                    </div>
                  </div>
                  <div className={styles.previewBars}>
                    {[
                      { label: "Keywords", value: 85, color: "#10b981" },
                      { label: "Skills", value: 68, color: "#06b6d4" },
                      { label: "Experience", value: 72, color: "#7c3aed" },
                      { label: "Formatting", value: 90, color: "#10b981" },
                      { label: "Impact", value: 55, color: "#f59e0b" },
                    ].map((item) => (
                      <div key={item.label} className={styles.previewBar}>
                        <div className={styles.previewBarLabel}>
                          <span>{item.label}</span>
                          <span style={{ color: item.color }}>{item.value}%</span>
                        </div>
                        <div className={styles.previewBarTrack}>
                          <div
                            className={styles.previewBarFill}
                            style={{ width: `${item.value}%`, background: item.color }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Stats */}
        <section className={styles.stats}>
          <div className="container">
            <div className={styles.statsGrid}>
              {stats.map((stat) => (
                <div key={stat.label} className={styles.statItem}>
                  <div className={styles.statValue}>{stat.value}</div>
                  <div className={styles.statLabel}>{stat.label}</div>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Features */}
        <section className={styles.features} id="features">
          <div className="container">
            <div className={styles.sectionHeader}>
              <h2>Everything You Need to <span className="gradient-text">Beat ATS</span></h2>
              <p>Powerful AI tools to optimize your resume and land more interviews</p>
            </div>
            <div className={styles.featureGrid}>
              {features.map((feature, i) => (
                <div key={feature.title} className={`glass-card ${styles.featureCard} animate-fade-in-up stagger-${i + 1}`}>
                  <div className={styles.featureIcon}>{feature.icon}</div>
                  <h3>{feature.title}</h3>
                  <p>{feature.description}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* CTA */}
        <section className={styles.cta}>
          <div className="container">
            <div className={styles.ctaCard}>
              <h2>Ready to Optimize Your Resume?</h2>
              <p>Join thousands of job seekers who&apos;ve improved their ATS scores with ApplyPro</p>
              <Link href="/register" className="btn btn-primary btn-lg">
                Get Started Free →
              </Link>
            </div>
          </div>
        </section>

        {/* Footer */}
        <footer className={styles.footer}>
          <div className="container">
            <div className={styles.footerContent}>
              <span>© 2025 ApplyPro — Built by Rupesh</span>
              <div className={styles.footerLinks}>
                <a href="https://github.com/rupesh23514/ApplyPro" target="_blank" rel="noopener noreferrer">GitHub</a>
              </div>
            </div>
          </div>
        </footer>
      </main>
    </>
  );
}
