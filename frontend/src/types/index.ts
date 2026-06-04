// ============================================
// ApplyPro TypeScript Types
// ============================================

// --- Auth ---
export interface User {
  id: number;
  email: string;
  full_name: string;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface RegisterData {
  email: string;
  full_name: string;
  password: string;
}

// --- Score ---
export interface ScoreBreakdown {
  keyword_match: number;
  skills_gap: number;
  experience_relevance: number;
  formatting_score: number;
  impact_language: number;
}

export interface SectionScore {
  score: number;
  feedback: string;
}

export interface ScoreResponse {
  resume_id: number;
  overall_score: number;
  breakdown: ScoreBreakdown;
  missing_keywords: string[];
  suggestions: string[];
  section_scores: Record<string, SectionScore>;
}

// --- Rewrite ---
export interface RewriteSection {
  original: string;
  rewritten: string;
}

export interface SkillsRewrite {
  original: string[];
  rewritten: string[];
  added: string[];
}

export interface ExperienceRewrite {
  original: string;
  rewritten: string;
}

export interface RewriteData {
  name: string;
  contact: string;
  summary: RewriteSection;
  skills: SkillsRewrite;
  experience: ExperienceRewrite[];
  education: RewriteSection;
}

export interface RewriteResponse {
  resume_id: number;
  rewrite_data: RewriteData;
  changes_made: string[];
  score_used: {
    overall_score: number;
    missing_keywords: string[];
  };
}

// --- Resume / Report ---
export interface ResumeRecord {
  id: number;
  filename: string;
  job_title: string | null;
  job_description: string;
  overall_score: number | null;
  score_breakdown: ScoreBreakdown | null;
  missing_keywords: string[] | null;
  suggestions: string[] | null;
  section_scores: Record<string, SectionScore> | null;
  rewrite_data: RewriteData | null;
  created_at: string;
  updated_at: string;
}

export interface ResumeListResponse {
  resumes: ResumeRecord[];
  total: number;
  page: number;
  per_page: number;
}
