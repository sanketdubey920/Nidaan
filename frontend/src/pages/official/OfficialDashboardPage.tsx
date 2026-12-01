import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../../lib/api";
import { useLang } from "../../context/LangContext";
import { Badge, Card, ErrorState, PageHeader, SkeletonBlock } from "../../components/UI";

interface OfficialOverview {
  department: string;
  kpis: {
    department_complaints: number;
    active_issue_cases: number;
    repeat_complaints: number;
    high_priority_issues: number;
    pending_root_cause_reviews: number;
    pending_interventions: number;
  };
  priority_issues: Array<{
    issue_id: string;
    title: string;
    ward: string;
    district: string;
    priority_score: number;
    priority_label: string;
    status: string;
  }>;
  root_cause_recommendations: Array<{
    issue_id: string;
    predicted_cause: string;
    confidence: number;
    verification_status: string;
    recommended_action: string;
  }>;
  pending_actions: Array<{
    intervention_id: string;
    recommended_action: string;
    ward: string;
    status: string;
    progress_pct: number;
  }>;
  trends: Array<{ week: string; count: number }>;
  critical_notifications: Array<{ id: number; title: string; location: string; severity: string }>;
}

interface BoomerangRiskItem {
  issue_id: string;
  title: string;
  district: string;
  boomerang_risk_score: number;
  risk_tier: "Critical" | "High" | "Moderate" | "Low";
  risk_factors: string[];
  recommended_preclosure_check: string;
}

interface BoomerangRiskResponse {
  total_active_assessed: number;
  high_or_critical_count: number;
  items: BoomerangRiskItem[];
}

export const OfficialDashboardPage: React.FC = () => {
  const { bi } = useLang();
  const [data, setData] = useState<OfficialOverview | null>(null);
  const [riskData, setRiskData] = useState<BoomerangRiskResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      api.get<OfficialOverview>("/official/overview"),
      api.get<BoomerangRiskResponse>("/official/boomerang-risk").catch(() => null),
    ])
      .then(([ovRes, riskRes]) => {
        setData(ovRes.data);
        if (riskRes) setRiskData(riskRes.data);
      })
      .catch(() => setError(bi("Failed to load Departmental Operational Dashboard.", "विभागीय कार्य डैशबोर्ड लोड करने में विफल।")))
      .finally(() => setLoading(false));
  }, [bi]);

  if (loading) return <SkeletonBlock rows={6} />;
  if (error || !data) return <ErrorState message={error ?? "No data"} />;

  return (
    <div>
      <PageHeader
        title={`${data.department} — ${bi("Operational Action Portal", "विभागीय कार्य पोर्टल")}`}
        description={bi(
          "Department-scoped decision workspace: investigate recurring Issue Cases, verify root causes, and approve preventive interventions.",
          "विभाग-विशिष्ट कार्यक्षेत्र: पुनरावृत्ति प्रकरणों की जांच करें, मूल कारण सत्यापित करें और निवारक हस्तक्षेप स्वीकृत करें।"
        )}
      />

      <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-6">
        {[
          { label: bi("Dept Complaints", "विभागीय शिकायतें"), value: data.kpis.department_complaints },
          { label: bi("Active Issue Cases", "सक्रिय समस्या प्रकरण"), value: data.kpis.active_issue_cases },
          { label: bi("Repeat Complaints", "पुनरावृत्ति शिकायतें"), value: data.kpis.repeat_complaints },
          { label: bi("High Priority", "उच्च प्राथमिकता"), value: data.kpis.high_priority_issues },
          { label: bi("Pending Root Cause", "लंबित मूल कारण"), value: data.kpis.pending_root_cause_reviews },
          { label: bi("Pending Actions", "लंबित कार्रवाई"), value: data.kpis.pending_interventions },
        ].map((k) => (
          <div key={k.label} className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="text-xs font-medium text-slate-500">{k.label}</div>
            <div className="mt-1 text-xl font-bold text-slate-900">{k.value}</div>
          </div>
        ))}
      </div>

      <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card
          title={bi("Priority Issues Requiring Attention", "ध्यान देने योग्य प्राथमिकता प्रकरण")}
          action={
            <Link to="/official/issue-cases" className="text-xs font-semibold text-emerald-700 hover:underline">
              {bi("All Cases →", "सभी प्रकरण →")}
            </Link>
          }
        >
          <ul className="divide-y divide-slate-100 text-xs">
            {(data.priority_issues ?? []).map((ic) => (
              <li key={ic.issue_id} className="flex items-center justify-between py-2.5">
                <div>
                  <Link to={`/official/issue-cases/${ic.issue_id}`} className="font-semibold text-slate-900 hover:text-emerald-700">
                    {ic.issue_id} · {ic.title}
                  </Link>
                  <div className="text-slate-500">{ic.district} ({ic.ward})</div>
                </div>
                <Badge variant={ic.priority_label === "Critical" ? "red" : "amber"}>
                  {ic.priority_label} ({ic.priority_score})
                </Badge>
              </li>
            ))}
          </ul>
        </Card>

        <Card title={bi("Department Complaint Trends", "विभागीय शिकायत प्रवृत्ति")}>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.trends ?? []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="week" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="count" name="Complaints" stroke="#059669" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card
          title={bi("Root Cause Recommendations (Review Queue)", "मूल कारण सिफारिशें (समीक्षा सूची)")}
          action={
            <Link to="/official/root-cause" className="text-xs font-semibold text-emerald-700 hover:underline">
              {bi("Review & Verify →", "समीक्षा एवं सत्यापन →")}
            </Link>
          }
        >
          <ul className="divide-y divide-slate-100 text-xs">
            {(data.root_cause_recommendations ?? []).map((rc) => (
              <li key={rc.issue_id} className="py-2.5">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-900">{rc.issue_id} · {rc.predicted_cause}</span>
                  <Badge variant={rc.verification_status === "Verified Finding" ? "emerald" : "amber"}>
                    {rc.verification_status}
                  </Badge>
                </div>
                <p className="mt-1 text-slate-600">{rc.recommended_action}</p>
              </li>
            ))}
          </ul>
        </Card>

        <Card
          title={bi("Intervention Progress & Critical Alerts", "हस्तक्षेप प्रगति एवं महत्वपूर्ण अलर्ट")}
          action={
            <Link to="/official/interventions" className="text-xs font-semibold text-emerald-700 hover:underline">
              {bi("Manage Interventions →", "हस्तक्षेप प्रबंधन →")}
            </Link>
          }
        >
          <div className="space-y-2.5 text-xs">
            {(data.critical_notifications ?? []).map((n) => (
              <div key={n.id} className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2">
                <strong className="text-amber-950">{n.title}</strong> — {n.location} ({n.severity})
              </div>
            ))}
            {(data.pending_actions ?? []).map((iv) => (
              <div key={iv.intervention_id} className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2">
                <div>
                  <div className="font-semibold">{iv.intervention_id} ({iv.ward})</div>
                  <div className="text-slate-600">{iv.recommended_action}</div>
                </div>
                <Badge variant="blue">{iv.status} ({iv.progress_pct}%)</Badge>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="mt-6">
        <Card
          title={bi("Pre-Closure Boomerang Risk Guard", "निराकरण-पूर्व बूमरैंग जोखिम सुरक्षा")}
          subtitle={bi(
            `${riskData?.high_or_critical_count ?? 0} high/critical risk open case(s) flagged before premature closure`,
            `असमय निराकरण से पहले ${riskData?.high_or_critical_count ?? 0} उच्च/गंभीर जोखिम प्रकरण चिह्नित`
          )}
          action={
            <Link to="/official/closure-integrity" className="text-xs font-semibold text-emerald-700 hover:underline">
              {bi("Integrity Audit →", "गुणवत्ता ऑडिट →")}
            </Link>
          }
        >
          {(riskData?.items ?? []).length === 0 ? (
            <p className="text-xs text-slate-500">
              {bi("No active cases currently flagged for pre-closure review.", "वर्तमान में समीक्षा हेतु कोई सक्रिय जोखिम प्रकरण नहीं है।")}
            </p>
          ) : (
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {(riskData?.items ?? []).slice(0, 4).map((item) => (
                <div key={item.issue_id} className="rounded-lg border border-slate-200 p-3 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <Link to={`/official/issue-cases/${item.issue_id}`} className="font-semibold text-slate-900 hover:text-emerald-700">
                      {item.issue_id} · {item.title}
                    </Link>
                    <Badge variant={item.risk_tier === "Critical" ? "red" : item.risk_tier === "High" ? "amber" : "blue"}>
                      {item.risk_tier} ({item.boomerang_risk_score})
                    </Badge>
                  </div>
                  <p className="mt-1 text-slate-600">{item.recommended_preclosure_check}</p>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
};
