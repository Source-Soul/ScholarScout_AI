import { Bot } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

export function AssistantPage() {
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Bot className="h-5 w-5 text-primary" />
            <CardTitle>Local AI Scholarship Assistant</CardTitle>
          </div>
          <Badge variant="unavailable">Scheduled: Phases 3 & 7</Badge>
        </div>
        <CardDescription>
          Powered locally by Ollama (`qwen2.5:3b-instruct-q4_K_M`, CPU-only,
          1 concurrent generation) grounded on verified database records.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-2 text-sm text-muted-foreground">
        <p>
          AI chat is currently disabled while the Phase 1 foundation is in place.
          No responses are simulated.
        </p>
        <p>
          Once connected, if Ollama or the local computer goes offline, database
          search, filtering, and saved scholarships will continue to work with an
          explicit AI-unavailable notice.
        </p>
      </CardContent>
    </Card>
  );
}
