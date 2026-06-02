import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ApplyPro — AI-Powered ATS Resume Scorer & Rewriter",
  description: "Score your resume against any job description, get detailed ATS feedback, and auto-rewrite your resume for better matching — all powered by AI.",
  keywords: ["ATS", "resume", "scorer", "rewriter", "AI", "job application"],
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>
        {children}
      </body>
    </html>
  );
}
