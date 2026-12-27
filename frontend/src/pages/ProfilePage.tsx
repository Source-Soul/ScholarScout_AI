import { useEffect, useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { LogOut, ShieldAlert, UserCheck } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { fetchMyProfile, updateMyProfile } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

export function ProfilePage() {
  const { configured, loading, user, accessToken, signIn, signUp, signOut } = useAuth();
  const queryClient = useQueryClient();

  // Auth form state
  const [authMode, setAuthMode] = useState<"signin" | "signup">("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [authMessage, setAuthMessage] = useState<string | null>(null);
  const [authError, setAuthError] = useState<string | null>(null);
  const [authSubmitting, setAuthSubmitting] = useState(false);

  // Profile form state
  const [profileName, setProfileName] = useState("");
  const [citizenship, setCitizenship] = useState("");
  const [educationLevel, setEducationLevel] = useState("");
  const [fieldOfStudy, setFieldOfStudy] = useState("");
  const [gpa, setGpa] = useState("");
  const [gpaScale, setGpaScale] = useState("4.0");
  const [englishTest, setEnglishTest] = useState("");
  const [englishScore, setEnglishScore] = useState("");
  const [preferredCountries, setPreferredCountries] = useState("");
  const [saveMessage, setSaveMessage] = useState<string | null>(null);

  const profileQuery = useQuery({
    queryKey: ["my-profile", user?.id],
    queryFn: () => fetchMyProfile(accessToken!),
    enabled: Boolean(configured && accessToken),
    retry: 1,
  });

  useEffect(() => {
    const p = profileQuery.data;
    if (!p) return;
    setProfileName(p.full_name ?? "");
    setCitizenship(p.citizenship_country ?? "");
    setEducationLevel(p.education_level ?? "");
    setFieldOfStudy(p.field_of_study ?? "");
    setGpa(p.gpa !== null && p.gpa !== undefined ? String(p.gpa) : "");
    setGpaScale(p.gpa_scale !== null && p.gpa_scale !== undefined ? String(p.gpa_scale) : "4.0");
    setEnglishTest(p.english_test_type ?? "");
    setEnglishScore(
      p.english_test_score !== null && p.english_test_score !== undefined
        ? String(p.english_test_score)
        : "",
    );
    setPreferredCountries((p.preferred_countries ?? []).join(", "));
  }, [profileQuery.data]);

  const updateMutation = useMutation({
    mutationFn: () => {
      const countries = preferredCountries
        .split(",")
        .map((c) => c.trim())
        .filter(Boolean);
      return updateMyProfile(accessToken!, {
        full_name: profileName.trim() || null,
        citizenship_country: citizenship.trim() || null,
        education_level: educationLevel.trim() || null,
        field_of_study: fieldOfStudy.trim() || null,
        gpa: gpa.trim() ? Number(gpa) : null,
        gpa_scale: gpaScale.trim() ? Number(gpaScale) : null,
        english_test_type: englishTest.trim() || null,
        english_test_score: englishScore.trim() ? Number(englishScore) : null,
        preferred_countries: countries,
      });
    },
    onSuccess: (updated) => {
      queryClient.setQueryData(["my-profile", user?.id], updated);
      setSaveMessage("Profile saved to PostgreSQL.");
    },
    onError: () => {
      setSaveMessage(null);
    },
  });

  async function handleAuthSubmit(event: FormEvent) {
    event.preventDefault();
    setAuthError(null);
    setAuthMessage(null);
    setAuthSubmitting(true);
    try {
      if (authMode === "signin") {
        const { error } = await signIn(email.trim(), password);
        if (error) setAuthError(error);
      } else {
        const { error, needsConfirmation } = await signUp(
          email.trim(),
          password,
          fullName.trim() || undefined,
        );
        if (error) {
          setAuthError(error);
        } else if (needsConfirmation) {
          setAuthMessage("Account created. Check your email to confirm before signing in.");
        } else {
          setAuthMessage("Account created and signed in.");
        }
      }
    } finally {
      setAuthSubmitting(false);
    }
  }

  if (!configured) {
    return (
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <ShieldAlert className="h-5 w-5 text-amber-700" />
              <CardTitle>Supabase Auth Not Connected Yet</CardTitle>
            </div>
            <Badge variant="warning">Configuration needed</Badge>
          </div>
          <CardDescription>
            Database models, Alembic migrations, RLS policies, and JWT-protected
            backend routes are ready — connect your free Supabase project to sign in.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3 text-sm text-muted-foreground">
          <ol className="list-decimal space-y-1.5 pl-5">
            <li>Create a free project at supabase.com (no credit card required).</li>
            <li>
              Add <code>DATABASE_URL</code>, <code>SUPABASE_URL</code>, and{" "}
              <code>SUPABASE_JWT_SECRET</code> to <code>backend/.env</code>.
            </li>
            <li>
              Run <code>alembic upgrade head</code> and apply{" "}
              <code>backend/scripts/supabase_rls.sql</code> in the Supabase SQL Editor.
            </li>
            <li>
              Add public-only <code>VITE_SUPABASE_URL</code> and{" "}
              <code>VITE_SUPABASE_ANON_KEY</code> to <code>frontend/.env.local</code>{" "}
              and restart Vite.
            </li>
          </ol>
          <p className="text-xs">
            Never place <code>SUPABASE_SERVICE_ROLE_KEY</code> or{" "}
            <code>DATABASE_URL</code> in frontend environment files.
          </p>
        </CardContent>
      </Card>
    );
  }

  if (loading) {
    return (
      <Card>
        <CardContent className="py-6 text-sm text-muted-foreground">
          Checking authentication session…
        </CardContent>
      </Card>
    );
  }

  if (!user) {
    return (
      <Card className="mx-auto max-w-md">
        <CardHeader>
          <div className="flex items-center gap-2">
            <UserCheck className="h-5 w-5 text-primary" />
            <CardTitle>{authMode === "signin" ? "Sign In" : "Create Account"}</CardTitle>
          </div>
          <CardDescription>
            Sign in with Supabase Auth to store your eligibility profile, saved
            scholarships, and application tracker securely under Row Level Security.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form className="space-y-3" onSubmit={handleAuthSubmit}>
            {authMode === "signup" && (
              <div>
                <label className="mb-1 block text-xs font-medium">Full name</label>
                <input
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Optional"
                />
              </div>
            )}
            <div>
              <label className="mb-1 block text-xs font-medium">Email</label>
              <input
                className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium">Password</label>
              <input
                className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>

            {authError && <p className="text-xs text-red-700">{authError}</p>}
            {authMessage && <p className="text-xs text-emerald-700">{authMessage}</p>}

            <Button className="w-full" type="submit" disabled={authSubmitting}>
              {authSubmitting
                ? "Please wait…"
                : authMode === "signin"
                  ? "Sign In"
                  : "Create Account"}
            </Button>
          </form>

          <button
            type="button"
            className="mt-4 w-full text-center text-xs text-primary hover:underline"
            onClick={() => {
              setAuthMode(authMode === "signin" ? "signup" : "signin");
              setAuthError(null);
              setAuthMessage(null);
            }}
          >
            {authMode === "signin"
              ? "Need an account? Sign up"
              : "Already have an account? Sign in"}
          </button>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <CardTitle>Applicant Eligibility Profile</CardTitle>
              <CardDescription>
                Signed in as {user.email}
                {profileQuery.data?.role ? ` · Role: ${profileQuery.data.role}` : ""}
              </CardDescription>
            </div>
            <Button variant="outline" size="sm" onClick={() => void signOut()}>
              <LogOut className="h-4 w-4" />
              Sign Out
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {profileQuery.isLoading && (
            <p className="text-sm text-muted-foreground">Loading profile from API…</p>
          )}

          {profileQuery.isError && (
            <p className="text-sm text-amber-800">
              Could not load your profile from the backend ({(profileQuery.error as Error).message}).
              Make sure the FastAPI backend is running and Supabase settings match.
            </p>
          )}

          {profileQuery.data && (
            <form
              className="grid gap-3 sm:grid-cols-2"
              onSubmit={(e) => {
                e.preventDefault();
                setSaveMessage(null);
                updateMutation.mutate();
              }}
            >
              <div>
                <label className="mb-1 block text-xs font-medium">Full name</label>
                <input
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={profileName}
                  onChange={(e) => setProfileName(e.target.value)}
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Citizenship country</label>
                <input
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={citizenship}
                  onChange={(e) => setCitizenship(e.target.value)}
                  placeholder="e.g. Bangladesh"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Education level</label>
                <input
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={educationLevel}
                  onChange={(e) => setEducationLevel(e.target.value)}
                  placeholder="e.g. Bachelor's, Master's, PhD"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Field of study</label>
                <input
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={fieldOfStudy}
                  onChange={(e) => setFieldOfStudy(e.target.value)}
                  placeholder="e.g. Computer Science"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">GPA</label>
                <input
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  type="number"
                  step="0.01"
                  value={gpa}
                  onChange={(e) => setGpa(e.target.value)}
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">GPA scale</label>
                <input
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  type="number"
                  step="0.1"
                  value={gpaScale}
                  onChange={(e) => setGpaScale(e.target.value)}
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">English test type</label>
                <input
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={englishTest}
                  onChange={(e) => setEnglishTest(e.target.value)}
                  placeholder="IELTS / TOEFL / Duolingo"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">English test score</label>
                <input
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  type="number"
                  step="0.5"
                  value={englishScore}
                  onChange={(e) => setEnglishScore(e.target.value)}
                />
              </div>
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-medium">
                  Preferred countries (comma-separated)
                </label>
                <input
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  value={preferredCountries}
                  onChange={(e) => setPreferredCountries(e.target.value)}
                  placeholder="Germany, Japan, United Kingdom"
                />
              </div>

              <div className="flex items-center gap-3 sm:col-span-2">
                <Button type="submit" disabled={updateMutation.isPending}>
                  {updateMutation.isPending ? "Saving…" : "Save Profile"}
                </Button>
                {saveMessage && <span className="text-xs text-emerald-700">{saveMessage}</span>}
                {updateMutation.isError && (
                  <span className="text-xs text-red-700">
                    {(updateMutation.error as Error).message}
                  </span>
                )}
              </div>
            </form>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
