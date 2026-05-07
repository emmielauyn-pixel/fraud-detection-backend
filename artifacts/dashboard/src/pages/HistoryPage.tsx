import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Loader2, RefreshCw, CheckCircle2, Clock, AlertTriangle, Ban, ShieldAlert } from "lucide-react";
import { Button } from "@/components/ui/button";

interface HistoryRow {
  id: number;
  name: string | null;
  email: string | null;
  phone: string | null;
  company: string | null;
  job_title: string | null;
  answers: string | null;
  timestamp: string | null;
  score: number;
  label: string;
  created_at: string;
}

const LABEL_CONFIG: Record<string, { color: string; icon: React.ReactNode; text: string }> = {
  approve: {
    color: "bg-green-100 text-green-800 border-green-200",
    icon: <CheckCircle2 className="h-3 w-3" />,
    text: "Approve",
  },
  likely_approve: {
    color: "bg-green-100 text-green-800 border-green-200",
    icon: <CheckCircle2 className="h-3 w-3" />,
    text: "Likely Approve",
  },
  manual_review: {
    color: "bg-yellow-100 text-yellow-800 border-yellow-200",
    icon: <Clock className="h-3 w-3" />,
    text: "Manual Review",
  },
  quarantine: {
    color: "bg-orange-100 text-orange-800 border-orange-200",
    icon: <AlertTriangle className="h-3 w-3" />,
    text: "Quarantine",
  },
  reject: {
    color: "bg-red-100 text-red-800 border-red-200",
    icon: <Ban className="h-3 w-3" />,
    text: "Reject",
  },
  blacklist: {
    color: "bg-red-100 text-red-800 border-red-200",
    icon: <ShieldAlert className="h-3 w-3" />,
    text: "Blacklist",
  },
};

function getLabelConfig(label: string) {
  return (
    LABEL_CONFIG[label.toLowerCase()] ?? {
      color: "bg-gray-100 text-gray-800 border-gray-200",
      icon: <AlertTriangle className="h-3 w-3" />,
      text: label,
    }
  );
}

function ScoreBadge({ score }: { score: number }) {
  const color =
    score <= 25
      ? "text-green-700 bg-green-50"
      : score <= 50
      ? "text-yellow-700 bg-yellow-50"
      : score <= 75
      ? "text-orange-700 bg-orange-50"
      : "text-red-700 bg-red-50";
  return (
    <span className={`inline-block px-2 py-0.5 rounded text-xs font-bold tabular-nums ${color}`}>
      {score}
    </span>
  );
}

export default function HistoryPage() {
  const [rows, setRows] = useState<HistoryRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch("/api/history");
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setRows(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load history");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  return (
    <Card>
      <CardHeader className="flex flex-row items-start justify-between">
        <div>
          <CardTitle>Evaluation History</CardTitle>
          <CardDescription>Last 20 evaluations, most recent first.</CardDescription>
        </div>
        <Button variant="outline" size="sm" onClick={load} disabled={loading}>
          <RefreshCw className={`h-4 w-4 mr-1.5 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </Button>
      </CardHeader>
      <CardContent>
        {loading && (
          <div className="flex items-center justify-center py-12 text-muted-foreground">
            <Loader2 className="h-5 w-5 animate-spin mr-2" /> Loading…
          </div>
        )}
        {error && (
          <p className="text-sm text-destructive bg-destructive/10 border border-destructive/20 rounded-md px-3 py-2">
            {error}
          </p>
        )}
        {!loading && !error && rows.length === 0 && (
          <p className="text-center text-muted-foreground py-12 text-sm">No evaluations yet.</p>
        )}
        {!loading && rows.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left text-muted-foreground">
                  <th className="pb-2 pr-4 font-medium">#</th>
                  <th className="pb-2 pr-4 font-medium">Name</th>
                  <th className="pb-2 pr-4 font-medium">Email</th>
                  <th className="pb-2 pr-4 font-medium">Company</th>
                  <th className="pb-2 pr-4 font-medium">Score</th>
                  <th className="pb-2 pr-4 font-medium">Label</th>
                  <th className="pb-2 font-medium">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {rows.map((row) => {
                  const cfg = getLabelConfig(row.label);
                  return (
                    <tr key={row.id} className="hover:bg-muted/40 transition-colors">
                      <td className="py-2.5 pr-4 text-muted-foreground tabular-nums">{row.id}</td>
                      <td className="py-2.5 pr-4 font-medium truncate max-w-[140px]">
                        {row.name ?? <span className="text-muted-foreground italic">—</span>}
                      </td>
                      <td className="py-2.5 pr-4 text-muted-foreground truncate max-w-[180px]">
                        {row.email ?? <span className="italic">—</span>}
                      </td>
                      <td className="py-2.5 pr-4 text-muted-foreground truncate max-w-[140px]">
                        {row.company ?? <span className="italic">—</span>}
                      </td>
                      <td className="py-2.5 pr-4">
                        <ScoreBadge score={row.score} />
                      </td>
                      <td className="py-2.5 pr-4">
                        <span
                          className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold border ${cfg.color}`}
                        >
                          {cfg.icon}
                          {cfg.text}
                        </span>
                      </td>
                      <td className="py-2.5 text-muted-foreground text-xs whitespace-nowrap">
                        {new Date(row.created_at).toLocaleString()}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
