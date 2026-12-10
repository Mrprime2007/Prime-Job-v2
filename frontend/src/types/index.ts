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
  name: string;
  slug: string;
  sector: string;
  company_size: string;
  description: string;
  website: string;
  logo: string | null;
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
  weights: { skills: number; experience: number; location: number };
  breakdown: { skills_score: number; experience_score: number; location_score: number };
  matched_skills: string[];
  missing_skills: string[];
  note: string;
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}
