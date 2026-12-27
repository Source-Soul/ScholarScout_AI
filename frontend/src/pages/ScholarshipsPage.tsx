import { Search } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

export function ScholarshipsPage() {
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Search className="h-5 w-5 text-primary" />
            <CardTitle>Scholarship Directory</CardTitle>
          </div>
          <Badge variant="unavailable">Scheduled: Phase 4</Badge>
        </div>
        <CardDescription>
          Indexed, paginated scholarship search with strict expiry filtering and
          traceable official sources.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-2 text-sm text-muted-foreground">
        <p>
          No scholarship records are displayed yet because Supabase PostgreSQL
          (Phase 2) and the scholarship schema/search endpoints (Phase 4) are not
          configured.
        </p>
        <p>
          When enabled, every record will display its official source URL, last
          checked timestamp, verification status, application status, and missing
          information — and expired opportunities will never appear as open.
        </p>
      </CardContent>
    </Card>
  );
}
