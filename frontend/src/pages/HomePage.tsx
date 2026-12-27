import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, Clock, HelpCircle, Server, ShieldCheck } from "lucide-react";
import { fetchSystemStatus } from "@/lib/api";
import { env } from "@/lib/env";
import { StatusBadge } from "@/components/StatusBadge";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

const phases = [
  { id: 1, title: "Frontend & backend foundation", status: "Done" },
  { id: 2, title: "Supabase PostgreSQL & auth", status: "Active" },
  { id: 3, title: "Local Ollama integration (Qwen2.5 3B)", status: "Pending" },
  { id: 4, title: "Scholarship database & search", status: "Pending" },
  { id: 5, title: "Official-source discovery & verification", status: "Pending" },
  { id: 6, title: "RAG (all-MiniLM-L6-v2) & eligibility engine", status: "Pending" },
  { id: 7, title: "Chatbot & citation interface", status: "Pending" },
  { id: 8, title: "APScheduler monitoring", status: "Pending" },
  { id: 9, title: "Cloudflare Pages & Tunnel deployment", status: "Pending" },
  { id: 10, title: "Security, performance & docs", status: "Pending" },
];

export function HomePage() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["system-status"],
    queryFn: fetchSystemStatus,
    retry: 1,
  });

  const componentEntries = data ? Object.entries(data.components) : [];

  return (
    <div className="space-y-6">
      <section className="rounded-xl border bg-card p-6 shadow-sm">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div className="space-y-1.5">
            <Badge variant="secondary">Phase 2 · Database & Auth</Badge>
            <h1 className="text-2xl font-bold tracking-tight">
              ScholarScout AI Control Panel
            </h1>
            <p className="max-w-2xl text-sm text-muted-foreground">
              Built for a 16 GB RAM Windows machine with CPU-only local AI. Every
              scholarship record must carry a traceable official source, explicit
              verification status, and accurate deadline state.
            </p>
          </div>
          <div className="rounded-md border bg-muted/50 px-3 py-2 text-xs text-muted-foreground">
            <div className="flex items-center gap-1.5 font-medium text-foreground">
              <Server className="h-3.5 w-3.5" />
              API Endpoint
            </div>
            <div className="mt-0.5 font-mono">{env.apiBaseUrl}</div>
          </div>
        </div>
      </section>

      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold tracking-tight">
            Live Subsystem Readiness
          </h2>
          {data?.timestamp && (
            <span className="text-xs text-muted-foreground">
              Checked {new Date(data.timestamp).toLocaleTimeString()}
            </span>
          )}
        </div>

        {isLoading && (
          <Card>
            <CardContent className="py-6 text-sm text-muted-foreground">
              Checking local backend readiness…
            </CardContent>
          </Card>
        )}

        {isError && (
          <Card className="border-amber-200 bg-amber-50/50">
            <CardHeader>
              <CardTitle>Backend Not Reachable</CardTitle>
              <CardDescription>
                Start the FastAPI backend locally (`uvicorn app.main:app --port 8000`)
                to inspect live subsystem statuses. No simulated data is displayed.
              </CardDescription>
            </CardHeader>
          </Card>
        )}

        {!isLoading && !isError && data && (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {componentEntries.map(([name, info]) => (
              <Card key={name}>
                <CardHeader className="pb-3">
                  <div className="flex items-center justify-between gap-2">
                    <CardTitle className="capitalize">{name}</CardTitle>
                    <StatusBadge state={info.state} />
                  </div>
                </CardHeader>
                <CardContent className="text-xs text-muted-foreground">
                  {info.detail}
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </section>

      <section className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader className="pb-2">
            <div className="flex items-center gap-2 text-emerald-700">
              <CheckCircle2 className="h-4 w-4" />
              <CardTitle>Verified</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">
            Confirmed directly against an official government, university, or
            programme source URL with a recorded check timestamp.
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <div className="flex items-center gap-2 text-amber-700">
              <Clock className="h-4 w-4" />
              <CardTitle>Needs Verification</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">
            Discovered via best-effort search or feeds, but pending official page
            confirmation before being treated as authoritative.
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <div className="flex items-center gap-2 text-slate-700">
              <HelpCircle className="h-4 w-4" />
              <CardTitle>Unavailable</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="text-xs text-muted-foreground">
            Source page cannot currently be accessed or deadline status cannot be
            established. Missing dates are never invented.
          </CardContent>
        </Card>
      </section>

      <section>
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-primary" />
              <CardTitle>Implementation Milestones</CardTitle>
            </div>
            <CardDescription>
              Each phase is implemented and tested sequentially before advancing.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid gap-2 sm:grid-cols-2">
              {phases.map((phase) => (
                <div
                  key={phase.id}
                  className="flex items-center justify-between rounded-md border px-3 py-2 text-sm"
                >
                  <span className="truncate">
                    <span className="mr-2 font-mono text-xs text-muted-foreground">
                      P{String(phase.id).padStart(2, "0")}
                    </span>
                    {phase.title}
                  </span>
                  <Badge
                    variant={
                      phase.status === "Done"
                        ? "verified"
                        : phase.status === "Active"
                          ? "default"
                          : "unavailable"
                    }
                  >
                    {phase.status}
                  </Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
