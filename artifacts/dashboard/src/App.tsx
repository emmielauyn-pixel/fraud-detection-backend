import { Switch, Route, Router as WouterRouter } from "wouter";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "@/components/ui/toaster";
import { TooltipProvider } from "@/components/ui/tooltip";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ShieldCheck } from "lucide-react";
import { useState } from "react";
import EvaluatePage from "@/pages/EvaluatePage";
import HistoryPage from "@/pages/HistoryPage";
import NotFound from "@/pages/not-found";

const queryClient = new QueryClient();

function Dashboard() {
  const [tab, setTab] = useState<"evaluate" | "history">("evaluate");

  return (
    <div className="min-h-screen bg-background">
      <header className="border-b bg-card shadow-sm">
        <div className="max-w-5xl mx-auto px-4 py-4 flex items-center gap-3">
          <ShieldCheck className="h-7 w-7 text-primary" />
          <div>
            <h1 className="text-xl font-bold text-foreground">RegVerify</h1>
            <p className="text-xs text-muted-foreground">Registration Fraud Detection</p>
          </div>
        </div>
        <div className="max-w-5xl mx-auto px-4">
          <Tabs value={tab} onValueChange={(v) => setTab(v as "evaluate" | "history")}>
            <TabsList className="border-0 bg-transparent rounded-none h-auto p-0 gap-0">
              <TabsTrigger
                value="evaluate"
                className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary data-[state=active]:bg-transparent data-[state=active]:shadow-none px-4 py-3 font-medium"
              >
                Evaluate
              </TabsTrigger>
              <TabsTrigger
                value="history"
                className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary data-[state=active]:bg-transparent data-[state=active]:shadow-none px-4 py-3 font-medium"
              >
                History
              </TabsTrigger>
            </TabsList>
          </Tabs>
        </div>
      </header>
      <main className="max-w-5xl mx-auto px-4 py-8">
        {tab === "evaluate" ? <EvaluatePage /> : <HistoryPage />}
      </main>
    </div>
  );
}

function Router() {
  return (
    <Switch>
      <Route path="/" component={Dashboard} />
      <Route component={NotFound} />
    </Switch>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <TooltipProvider>
        <WouterRouter base={import.meta.env.BASE_URL.replace(/\/$/, "")}>
          <Router />
        </WouterRouter>
        <Toaster />
      </TooltipProvider>
    </QueryClientProvider>
  );
}
