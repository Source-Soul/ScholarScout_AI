import { Badge } from "@/components/ui/badge";
import type { ComponentState } from "@/types/api";

const stateConfig: Record<
  ComponentState,
  { label: string; variant: "verified" | "warning" | "unavailable" | "offline" }
> = {
  online: { label: "Online", variant: "verified" },
  not_configured: { label: "Planned", variant: "unavailable" },
  offline: { label: "Offline", variant: "offline" },
  unavailable: { label: "Unavailable", variant: "warning" },
};

export function StatusBadge({ state }: { state: ComponentState }) {
  const cfg = stateConfig[state];
  return <Badge variant={cfg.variant}>{cfg.label}</Badge>;
}
