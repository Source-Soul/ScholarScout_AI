import { NavLink, Outlet } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, GraduationCap, RefreshCw } from "lucide-react";
import { fetchSystemStatus } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

const navItems = [
  { to: "/", label: "Overview", end: true },
  { to: "/scholarships", label: "Scholarships", end: false },
  { to: "/assistant", label: "AI Assistant", end: false },
  { to: "/profile", label: "Profile", end: false },
];

export function AppLayout() {
  const { data, isError, isFetching, refetch } = useQuery({
    queryKey: ["system-status"],
    queryFn: fetchSystemStatus,
    retry: 1,
    refetchInterval: 30_000,
  });

  const backendOnline = Boolean(data) && !isError;

  return (
    <div className="min-h-screen flex flex-col bg-background">
      <header className="sticky top-0 z-20 border-b bg-card/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary text-primary-foreground">
              <GraduationCap className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-semibold leading-tight tracking-tight">
                ScholarScout AI
              </p>
              <p className="text-xs text-muted-foreground leading-tight">
                Zero-Cost Official Scholarship Explorer
              </p>
            </div>
          </div>

          <nav className="hidden md:flex items-center gap-1">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  cn(
                    "rounded-md px-3 py-1.5 text-sm font-medium transition-colors",
                    isActive
                      ? "bg-accent text-accent-foreground"
                      : "text-muted-foreground hover:bg-muted hover:text-foreground",
                  )
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="flex items-center gap-2">
            <Badge variant={backendOnline ? "verified" : "offline"}>
              {backendOnline ? "Local API Online" : "Local API Offline"}
            </Badge>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => void refetch()}
              disabled={isFetching}
              aria-label="Refresh backend status"
            >
              <RefreshCw className={cn("h-4 w-4", isFetching && "animate-spin")} />
            </Button>
          </div>
        </div>

        <nav className="flex md:hidden items-center gap-1 overflow-x-auto border-t px-4 py-2">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                cn(
                  "shrink-0 rounded-md px-3 py-1 text-xs font-medium transition-colors",
                  isActive
                    ? "bg-accent text-accent-foreground"
                    : "text-muted-foreground hover:bg-muted hover:text-foreground",
                )
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </header>

      {isError && (
        <div className="border-b border-amber-200 bg-amber-50">
          <div className="mx-auto flex max-w-6xl items-start gap-2.5 px-4 py-2.5 text-sm text-amber-900 sm:px-6">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <p>
              <strong>Live backend unavailable:</strong> This static interface stays
              online, but live AI research and local API features pause while the
              host computer or Cloudflare Tunnel is offline. No results are fabricated.
            </p>
          </div>
        </div>
      )}

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6">
        <Outlet />
      </main>

      <footer className="border-t bg-card py-4">
        <div className="mx-auto flex max-w-6xl flex-col gap-1 px-4 text-xs text-muted-foreground sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <p>
            ScholarScout AI · Strictly zero-cost architecture (Cloudflare Pages +
            Supabase Free + Local FastAPI + Ollama).
          </p>
          <p>Best-effort local host — not an always-on production service.</p>
        </div>
      </footer>
    </div>
  );
}
