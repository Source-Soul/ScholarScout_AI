/**
 * Public frontend environment variables only.
 * NEVER place database service-role keys, JWT secrets, or admin tokens here.
 */
const rawApiBase = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

export const env = {
  apiBaseUrl: rawApiBase.replace(/\/+$/, ""),
  supabaseConfigured: Boolean(
    import.meta.env.VITE_SUPABASE_URL && import.meta.env.VITE_SUPABASE_ANON_KEY,
  ),
} as const;
