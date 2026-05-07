import { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Separator } from "@/components/ui/separator";
import { Loader2, AlertTriangle, CheckCircle2, Clock, Ban, ShieldAlert } from "lucide-react";

interface EvalResult {
  score: number;
  label: string;
  confidence: string;
  explanation: string;
  signals: string[];
  positive_signals: string[];
  pattern_signals?: string[];
  audit_trail?: {
    rule_signals: string[];
    pattern_signals: string[];
    model: string;
    fields_provided: string[];
    evaluated_at: string;
  };
}

const LABEL_CONFIG: Record<string, { color: string; icon: React.ReactNode; text: string }> = {
  approve: {
    color: "bg-green-100 text-green-800 border-green-200",
    icon: <CheckCircle2 className="h-4 w-4" />,
    text: "Approve",
  },
  likely_approve: {
    color: "bg-green-100 text-green-800 border-green-200",
    icon: <CheckCircle2 className="h-4 w-4" />,
    text: "Likely Approve",
  },
  manual_review: {
    color: "bg-yellow-100 text-yellow-800 border-yellow-200",
    icon: <Clock className="h-4 w-4" />,
    text: "Manual Review",
  },
  quarantine: {
    color: "bg-orange-100 text-orange-800 border-orange-200",
    icon: <AlertTriangle className="h-4 w-4" />,
    text: "Quarantine",
  },
  reject: {
    color: "bg-red-100 text-red-800 border-red-200",
    icon: <Ban className="h-4 w-4" />,
    text: "Reject",
  },
  blacklist: {
    color: "bg-red-100 text-red-800 border-red-200",
    icon: <ShieldAlert className="h-4 w-4" />,
    text: "Blacklist",
  },
};

function getLabelConfig(label: string) {
  return (
    LABEL_CONFIG[label.toLowerCase()] ?? {
      color: "bg-gray-100 text-gray-800 border-gray-200",
      icon: <AlertTriangle className="h-4 w-4" />,
      text: label,
    }
  );
}

function ScoreMeter({ score }: { score: number }) {
  const color =
    score <= 25 ? "bg-green-500" : score <= 50 ? "bg-yellow-500" : score <= 75 ? "bg-orange-500" : "bg-red-500";
  return (
    <div className="space-y-1.5">
      <div className="flex justify-between text-sm font-medium">
        <span>Risk Score</span>
        <span className="font-bold text-base">{score}/100</span>
      </div>
      <div className="h-3 w-full rounded-full bg-muted overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-700 ${color}`}
          style={{ width: `${score}%` }}
        />
      </div>
      <div className="flex justify-between text-xs text-muted-foreground">
        <span>Low risk</span>
        <span>High risk</span>
      </div>
    </div>
  );
}

export default function EvaluatePage() {
  const [form, setForm] = useState({
    name: "",
    email: "",
    phone: "",
    company: "",
    job_title: "",
    answers: "",
  });
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<EvalResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    setForm((f) => ({ ...f, [e.target.name]: e.target.value }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setResult(null);
    setError(null);
    try {
      const res = await fetch("/api/evaluate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...form, timestamp: new Date().toISOString() }),
      });
      if (!res.ok) {
        const detail = await res.json().catch(() => ({ detail: "Unknown error" }));
        throw new Error(detail.detail ?? `HTTP ${res.status}`);
      }
      const data = await res.json();
      setResult(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Request failed");
    } finally {
      setLoading(false);
    }
  };

  const labelCfg = result ? getLabelConfig(result.label) : null;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <Card>
        <CardHeader>
          <CardTitle>Registration Details</CardTitle>
          <CardDescription>Fill in the registration information to evaluate for fraud signals.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <Label htmlFor="name">Full Name</Label>
                <Input id="name" name="name" value={form.name} onChange={handleChange} placeholder="Jane Smith" />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="email">Email</Label>
                <Input id="email" name="email" type="email" value={form.email} onChange={handleChange} placeholder="jane@acme.com" />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <Label htmlFor="phone">Phone</Label>
                <Input id="phone" name="phone" value={form.phone} onChange={handleChange} placeholder="+1 555 000 0000" />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="company">Company</Label>
                <Input id="company" name="company" value={form.company} onChange={handleChange} placeholder="Acme Inc." />
              </div>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="job_title">Job Title</Label>
              <Input id="job_title" name="job_title" value={form.job_title} onChange={handleChange} placeholder="Head of Engineering" />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="answers">Answers / Notes</Label>
              <Textarea
                id="answers"
                name="answers"
                value={form.answers}
                onChange={handleChange}
                placeholder="Registration form answers or additional context..."
                rows={4}
              />
            </div>
            {error && (
              <p className="text-sm text-destructive bg-destructive/10 border border-destructive/20 rounded-md px-3 py-2">
                {error}
              </p>
            )}
            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? <><Loader2 className="h-4 w-4 mr-2 animate-spin" /> Evaluating…</> : "Run Evaluation"}
            </Button>
          </form>
        </CardContent>
      </Card>

      <div className="space-y-4">
        {!result && !loading && (
          <div className="h-full flex items-center justify-center text-muted-foreground text-sm border-2 border-dashed rounded-lg p-12">
            Results will appear here after evaluation.
          </div>
        )}
        {loading && (
          <div className="h-full flex items-center justify-center text-muted-foreground text-sm border-2 border-dashed rounded-lg p-12">
            <Loader2 className="h-5 w-5 animate-spin mr-2" /> Running AI evaluation…
          </div>
        )}
        {result && labelCfg && (
          <>
            <Card>
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <CardTitle>Evaluation Result</CardTitle>
                  <span
                    className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-sm font-semibold border ${labelCfg.color}`}
                  >
                    {labelCfg.icon}
                    {labelCfg.text}
                  </span>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <ScoreMeter score={result.score} />
                <Separator />
                <div>
                  <p className="text-sm font-medium mb-1">Explanation</p>
                  <p className="text-sm text-muted-foreground">{result.explanation}</p>
                </div>
                {result.positive_signals && result.positive_signals.length > 0 && (
                  <div>
                    <p className="text-sm font-medium mb-2 text-green-700">Positive Signals</p>
                    <ul className="space-y-1">
                      {result.positive_signals.map((s, i) => (
                        <li key={i} className="text-sm flex items-start gap-2">
                          <CheckCircle2 className="h-3.5 w-3.5 mt-0.5 text-green-600 shrink-0" />
                          <span className="text-muted-foreground">{s}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
                {result.signals && result.signals.length > 0 && (
                  <div>
                    <p className="text-sm font-medium mb-2 text-red-700">Risk Signals</p>
                    <ul className="space-y-1">
                      {result.signals.map((s, i) => (
                        <li key={i} className="text-sm flex items-start gap-2">
                          <AlertTriangle className="h-3.5 w-3.5 mt-0.5 text-orange-500 shrink-0" />
                          <span className="text-muted-foreground">{s}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </CardContent>
            </Card>

            {result.audit_trail && (
              <Card>
                <CardHeader className="pb-3">
                  <CardTitle className="text-base">Audit Trail</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4 text-sm">
                  <div>
                    <p className="font-medium text-muted-foreground mb-1.5">Rule-based signals</p>
                    {result.audit_trail.rule_signals.length === 0 ? (
                      <p className="text-muted-foreground italic">None</p>
                    ) : (
                      <ul className="space-y-1">
                        {result.audit_trail.rule_signals.map((s, i) => (
                          <li key={i} className="flex items-start gap-2">
                            <span className="mt-1 h-1.5 w-1.5 rounded-full bg-orange-400 shrink-0" />
                            {s}
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                  <Separator />
                  <div>
                    <p className="font-medium text-muted-foreground mb-1.5">Pattern signals</p>
                    {result.audit_trail.pattern_signals.length === 0 ? (
                      <p className="text-muted-foreground italic">None</p>
                    ) : (
                      <ul className="space-y-1">
                        {result.audit_trail.pattern_signals.map((s, i) => (
                          <li key={i} className="flex items-start gap-2">
                            <span className="mt-1 h-1.5 w-1.5 rounded-full bg-red-400 shrink-0" />
                            {s}
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                  <Separator />
                  <div className="grid grid-cols-2 gap-2 text-xs text-muted-foreground">
                    <div><span className="font-medium">Model:</span> {result.audit_trail.model}</div>
                    <div><span className="font-medium">Confidence:</span> {result.confidence}</div>
                    <div className="col-span-2">
                      <span className="font-medium">Evaluated:</span>{" "}
                      {new Date(result.audit_trail.evaluated_at).toLocaleString()}
                    </div>
                  </div>
                </CardContent>
              </Card>
            )}
          </>
        )}
      </div>
    </div>
  );
}
