export type ComponentState = "online" | "offline" | "not_configured" | "unavailable";

export interface ComponentStatus {
  state: ComponentState;
  detail: string;
  configured: boolean;
}

export interface HealthResponse {
  status: "ok";
  service: string;
  version: string;
  environment: string;
  timestamp: string;
}

export interface SystemStatusResponse {
  service: string;
  version: string;
  environment: string;
  timestamp: string;
  mode: "foundation" | "degraded" | "full";
  components: Record<string, ComponentStatus>;
  notice: string | null;
}

export type VerificationState = "verified" | "needs_verification" | "unavailable";

export interface UserProfile {
  id: string;
  email: string | null;
  full_name: string | null;
  role: string;
  citizenship_country: string | null;
  residence_country: string | null;
  education_level: string | null;
  field_of_study: string | null;
  gpa: number | null;
  gpa_scale: number | null;
  english_test_type: string | null;
  english_test_score: number | null;
  preferred_countries: string[];
  financial_need: boolean | null;
  updated_at: string;
}

export interface UserProfileUpdate {
  full_name?: string | null;
  citizenship_country?: string | null;
  residence_country?: string | null;
  education_level?: string | null;
  field_of_study?: string | null;
  gpa?: number | null;
  gpa_scale?: number | null;
  english_test_type?: string | null;
  english_test_score?: number | null;
  preferred_countries?: string[];
  financial_need?: boolean | null;
}
