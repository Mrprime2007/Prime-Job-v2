export type UserRole = "CANDIDAT" | "RECRUTEUR" | "PRESTATAIRE" | "ADMIN";

export interface Skill {
  id: number;
  name: string;
  slug: string;
  category: string;
}

export interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  full_name: string;
  role: UserRole;
  phone: string;
  city: string;
  country: string;
  avatar: string | null;
  is_email_verified: boolean;
  is_active: boolean;
  created_at: string;
}

export interface CompanyProfile {
  id: number;
  owner?: User;
  name: string;
  slug: string;
  sector: string;
  company_size: string;
  description: string;
  website: string;
  logo: string | null;
  cover_image: string | null;
  city: string;
  country: string;
  is_verified: boolean;
}

export interface CandidateProfile {
  id: number;
  user: User;
  headline: string;
  bio: string;
  years_of_experience: number;
  education_level: string;
  skills: Skill[];
  desired_locations: string[];
  desired_contract_types: string[];
  experiences: Array<{ role?: string; company?: string; period?: string; description?: string }>;
  education_history: Array<{ degree?: string; school?: string; year?: string }>;
  languages: string[];
  cv_file: string | null;
  portfolio_url: string;
  linkedin_url: string;
  availability: string;
}

export interface ProviderProfile {
  id: number;
  user: User;
  business_name: string;
  headline: string;
  bio: string;
  intervention_domains: string[];
  skills: Skill[];
  logo: string | null;
  cover_image: string | null;
  years_of_experience: number;
  hourly_rate_xaf: number | null;
  whatsapp_number: string;
  city: string;
  country: string;
  is_verified: boolean;
}

export interface Opportunity {
  id: number;
  opportunity_type: "EMPLOI" | "STAGE";
  company: CompanyProfile;
  title: string;
  slug: string;
  domain: string;
  description: string;
  missions: string;
  special_conditions: string;
  required_skills: Skill[];
  experience_level: string;
  min_experience_years: number;
  education_level: string;
  location_city: string;
  location_country: string;
  latitude?: number | null;
  longitude?: number | null;
  work_mode: string;
  contract_type: string;
  salary_min: number | null;
  salary_max: number | null;
  currency: string;
  internship_type: string;
  duration_months: number | null;
  stipend_xaf: number | null;
  status: string;
  deadline: string | null;
  views_count: number;
  applications_count: number;
  is_saved: boolean;
  match_score: number | null;
  published_at: string | null;
  created_at: string;
}

export interface ApplicationStatusHistory {
  id: number;
  old_status: string;
  new_status: string;
  changed_by_name: string;
  comment: string;
  created_at: string;
}

export interface ApplicationItem {
  id: number;
  opportunity_detail: Opportunity;
  candidate_detail: User;
  candidate_profile: CandidateProfile | null;
  cover_letter: string;
  cv_file: string | null;
  extra_document: string | null;
  status: "en_attente" | "en_cours_examen" | "preselectionnee" | "retenue" | "rejetee";
  match_score: number;
  recruiter_notes: string;
  status_history: ApplicationStatusHistory[];
  created_at: string;
}

export interface ServiceOffering {
  id: number;
  provider: ProviderProfile;
  title: string;
  slug: string;
  domain: string;
  description: string;
  realization_conditions: string;
  skills: Skill[];
  pricing_type: "horaire" | "forfait" | "sur_devis";
  price_xaf: number | null;
  currency: string;
  city: string;
  latitude?: number | null;
  longitude?: number | null;
  remote_available: boolean;
  is_active: boolean;
  requests_count: number;
  created_at: string;
}

export interface ServiceRequestItem {
  id: number;
  service: number;
  service_title: string;
  service_slug: string;
  requester?: number | null;
  requester_name: string;
  requester_email: string;
  requester_phone: string;
  message: string;
  budget_xaf: number | null;
  status: "nouvelle" | "acceptee" | "en_cours" | "terminee" | "annulee";
  provider_reply: string;
  created_at: string;
}

export interface NotificationItem {
  id: number;
  notification_type: string;
  title: string;
  message: string;
  link: string;
  is_read: boolean;
  created_at: string;
}

export interface PrimeMatchBreakdown {
  total_score: number;
  verdict: string;
  score_band?: string;
  confidence: number;
  weights: { skills: number; experience: number; location: number };
  breakdown: { skills_score: number; experience_score: number; location_score: number };
  matched_skills: string[];
  related_skills?: Array<{
    required: string;
    candidate: string;
    relation: string;
    credit: number;
  }>;
  missing_skills: string[];
  skill_evidence?: Array<{
    required: string;
    candidate: string;
    match: string;
    credit: number;
    importance?: string;
    weight?: number;
  }>;
  strengths?: string[];
  gaps?: string[];
  advice?: string[];
  ai_source?: string;
  ai_coach?: { message: string; priorities?: string[] };
  experience_note?: string;
  location_note?: string;
  role_note?: string;
  contract_note?: string;
  must_have_skills?: string[];
  adjacent_roles?: string[];
  interview_focus?: string[];
  quick_wins?: Array<{ action: string; impact: string; why: string }>;
  profile_completion?: number;
  profile_checklist?: Array<{ label: string; done: boolean; weight: number }>;
  signals?: {
    role_alignment?: { score: number; note: string };
    contract_fit?: { score: number; note: string };
  };
  note: string;
}

/* ------------------------------------------------------------------ */
/* PrimeCV / PrimeLettre                                              */
/* ------------------------------------------------------------------ */

export interface JobFamilyOption {
  id: string;
  label: string;
}

export interface JobFamilyListResponse {
  families: JobFamilyOption[];
  default: string;
  count: number;
  cv_types: CVTypeOption[];
  cv_styles: CVStyleOption[];
}

export interface CVTypeOption {
  id: string;
  label: string;
  description: string;
  reason: string;
  tip: string;
}

export interface CVStyleOption {
  id: string;
  label: string;
  description: string;
}

export interface CVTypeSummary {
  id: string;
  label: string;
  description?: string;
}

export interface CVEducationItem {
  degree: string;
  school: string;
  year: string;
}

export interface CVExperienceItem {
  title: string;
  company: string;
  period: string;
  bullets: string[];
}

export interface CVSkillGroup {
  label: string;
  items: string[];
}

export interface CVDocumentSection {
  type: "profil" | "competences" | "experiences" | "formation" | "langues" | string;
  title: string;
  content?: string;
  groups?: CVSkillGroup[];
  items?: Array<CVExperienceItem | CVEducationItem | string>;
}

export interface CVDocumentContact {
  email: string;
  phone: string;
  city: string;
  portfolio_url: string;
  linkedin_url: string;
  photo_url?: string;
}

export interface CVDocument {
  full_name: string;
  headline: string;
  target_role: string;
  job_family: JobFamilyOption;
  seniority: { id: string; label: string };
  contact: CVDocumentContact;
  summary: string;
  sections: CVDocumentSection[];
  ats_keywords: string[];
  cv_type?: CVTypeSummary;
  cv_style?: CVTypeSummary;
  recommended_cv_type?: CVTypeSummary;
}

export interface RewrittenExperience {
  original: string;
  improved: string;
  tip: string;
}

export interface PrimeCVResult {
  job_family: JobFamilyOption;
  target_role: string;
  sector: string;
  seniority: { id: string; label: string };
  cv_type: CVTypeOption;
  cv_style: CVStyleOption;
  recommended_cv_type: CVTypeOption;
  completeness_score: number;
  improved_headline: string;
  extracted_skills: string[];
  skill_groups: { core: string[]; tools: string[]; soft: string[] };
  rewritten_experiences: RewrittenExperience[];
  profile_summary: string;
  ats_keywords: string[];
  suggested_skills: string[];
  suggested_certifications: string[];
  tailoring_tips: string[];
  recommendations: string[];
  cv_document: CVDocument;
  ai_source?: string;
  ai_model?: string | null;
}

export interface CoverLetterStructureBlock {
  label: string;
  content: string;
}

export interface CoverLetterResult {
  language: "fr" | "en";
  job_family: JobFamilyOption;
  target_role: string;
  company: {
    name: string;
    sector: string;
    city: string;
    country: string;
    description: string;
  };
  subject: string;
  greeting: string;
  sender: {
    name: string;
    headline: string;
    email: string;
    phone: string;
    city: string;
  };
  recipient: { name: string; company: string; city: string };
  date: string;
  place: string;
  paragraphs: string[];
  closing: string;
  formula: string;
  signature: string;
  structure: CoverLetterStructureBlock[];
  full_text: string;
  word_count: number;
  tips: string[];
  warnings: string[];
  ai_polished?: boolean;
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface PrimeSearchChip {
  key: string;
  label: string;
  value?: string;
  values?: string[];
}

export interface PrimeSearchResponse {
  query: string;
  extracted_criteria: Record<string, unknown>;
  criteria_display: PrimeSearchChip[];
  count: number;
  total_found: number;
  results: Opportunity[];
  relaxed: boolean;
  removed_criteria: string[];
  notice: string | null;
  ai_guidance?: { summary?: string; tip?: string };
}

export interface ChatMessage {
  id: number;
  conversation: number;
  sender: number;
  sender_detail: User;
  body: string;
  attachment: string | null;
  read_at: string | null;
  is_mine: boolean;
  created_at: string;
}

export interface ConversationItem {
  id: number;
  participants: User[];
  other_participant: User | null;
  opportunity: number | null;
  opportunity_title: string;
  last_message: ChatMessage | null;
  unread_count: number;
  last_message_at: string;
  created_at: string;
}
