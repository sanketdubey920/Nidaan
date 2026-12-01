import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../../lib/api";
import { useLang } from "../../context/LangContext";
import { Badge, Card, ErrorState, PageHeader, SkeletonBlock } from "../../components/UI";

interface AnalystOverview {
  kpis: {
    total_records_analysed: number;
    detected_patterns: number;
    generated_issue_cases: number;
    repeat_complaint_rate: number;
    root_cause_predictions: number;
    active_anomalies: number;
  };
  data_quality: {
    records_processed: number;
    completeness_pct: number;
    missing_remarks: number;
    invalid_records: number;
  };
  root_cause_distribution: Array<{ cause: string; count: number }>;
  unverified_predictions: number;
  service_distribution: Array<{ service: string; count: number }>;
  recent_uploads: Array<{
    id: number;
    filename: string;
    processed_rows: number;
    pii_redactions: number;
    status: string;
    created_at: string;
  }>;
}

const COLORS = ["#059669", "#0f172a", "#0284c7", "#d97706", "#dc2626", "#64748b"];

export const AnalystDashboardPage: React.FC = () => {
  const { bi } = useLang();
  const [data, setData] = useState<AnalystOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<AnalystOverview>("/analyst/overview")
      .then((res) => setData(res.data))
      .catch(() => setError("Failed to load Analyst workspace."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <SkeletonBlock rows={6} />;
  if (error || !data) return <ErrorState message={error ?? "No data"} />;

  return (
    <div>
      <PageHeader
        title={bi("Data & Pattern Intelligence Workspace (Analyst)", "डेटा एवं पैटर्न विश्लेषण कार्यक्षेत्र (विश्लेषक)")}
        description={bi(
          "Data preparation, quality diagnostics, clustering patterns, prediction confidence, and anomaly monitoring.",
          "डेटा तैयारी, गुणवत्ता जांच, क्लस्टरिंग पैटर्न, पूर्वानुमान विश्वास स्तर और विसंगति निगरानी।"
        )}
        actions={
          <Link
            to="/analyst/upload"
            className="inline-flex min-h-9 items-center rounded-lg bg-emerald-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-emerald-800"
          >
            {bi("Upload Dataset", "डेटासेट अपलोड करें")}
          </Link>
        }
      />

      <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-6">
        {[
          { label: bi("Records Analysed", "विश्लेषित रिकॉर्ड"), value: data.kpis.total_records_analysed },
          { label: bi("Detected Patterns", "पहचाने गए पैटर्न"), value: data.kpis.detected_patterns },
          { label: bi("Issue Cases", "समस्या प्रकरण"), value: data.kpis.generated_issue_cases },
          { label: bi("Repeat Rate", "पुनरावृत्ति दर"), value: `${data.kpis.repeat_complaint_rate}%` },
          { label: bi("Root Cause Preds", "मूल कारण अनुमान"), value: data.kpis.root_cause_predictions },
          { label: bi("Active Anomalies", "सक्रिय विसंगतियां"), value: data.kpis.active_anomalies },
        ].map((k) => (
          <div key={k.label} className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="text-xs font-medium text-slate-500">{k.label}</div>
            <div className="mt-1 text-xl font-bold text-slate-900">{k.value}</div>
          </div>
        ))}
      </div>

      <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card
          title={bi("Root Cause Prediction Distribution", "मूल कारण पूर्वानुमान वितरण")}
          subtitle={bi(`${data.unverified_predictions} pending official verification`, `${data.unverified_predictions} अधिकारी सत्यापन हेतु लंबित`)}
        >
          <figure aria-label={bi("Root cause prediction pie chart", "मूल कारण पूर्वानुमान चार्ट")}>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={data.root_cause_distribution} dataKey="count" nameKey="cause" cx="50%" cy="50%" outerRadius={75} label>
                    {data.root_cause_distribution.map((_, idx) => (
                      <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <figcaption className="sr-only">
              Root cause distribution across {data.root_cause_distribution.length} predicted categories.
            </figcaption>
          </figure>
          <details className="mt-2 text-xs text-slate-700">
            <summary className="cursor-pointer font-semibold text-emerald-800 hover:underline">
              {bi("View chart data table", "चार्ट डेटा तालिका देखें")}
            </summary>
            <table className="mt-2 w-full text-left">
              <thead>
                <tr className="border-b border-slate-200">
                  <th scope="col" className="py-1 pr-3">{bi("Cause", "कारण")}</th>
                  <th scope="col" className="py-1">{bi("Count", "संख्या")}</th>
                </tr>
              </thead>
              <tbody>
                {data.root_cause_distribution.map((r) => (
                  <tr key={r.cause} className="border-b border-slate-100">
                    <td className="py-1 pr-3">{r.cause}</td>
                    <td className="py-1">{r.count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </details>
        </Card>

        <Card title={bi("Service-wise Pattern Volume", "सेवा-वार पैटर्न संख्या")}>
          <figure aria-label={bi("Service-wise pattern bar chart", "सेवा-वार पैटर्न बार चार्ट")}>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.service_distribution}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="service" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#047857" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <figcaption className="sr-only">
              Pattern counts across {data.service_distribution.length} service categories.
            </figcaption>
          </figure>
          <details className="mt-2 text-xs text-slate-700">
            <summary className="cursor-pointer font-semibold text-emerald-800 hover:underline">
              {bi("View chart data table", "चार्ट डेटा तालिका देखें")}
            </summary>
            <table className="mt-2 w-full text-left">
              <thead>
                <tr className="border-b border-slate-200">
                  <th scope="col" className="py-1 pr-3">{bi("Service", "सेवा")}</th>
                  <th scope="col" className="py-1">{bi("Patterns", "पैटर्न")}</th>
                </tr>
              </thead>
              <tbody>
                {data.service_distribution.map((s) => (
                  <tr key={s.service} className="border-b border-slate-100">
                    <td className="py-1 pr-3">{s.service}</td>
                    <td className="py-1">{s.count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </details>
        </Card>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card
          title={bi("Data Quality Summary", "डेटा गुणवत्ता सारांश")}
          action={
            <Link to="/analyst/data-quality" className="text-xs font-semibold text-emerald-700 hover:underline">
              {bi("Full Diagnostics →", "पूर्ण जांच →")}
            </Link>
          }
        >
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div className="rounded-lg border border-slate-200 p-3">
              <div className="text-slate-500">{bi("Completeness", "डेटा पूर्णता")}</div>
              <div className="mt-1 text-lg font-bold text-emerald-700">{data.data_quality.completeness_pct}%</div>
            </div>
            <div className="rounded-lg border border-slate-200 p-3">
              <div className="text-slate-500">{bi("Missing Closure Remarks", "अनुपस्थित निराकरण टिप्पणी")}</div>
              <div className="mt-1 text-lg font-bold text-slate-900">{data.data_quality.missing_remarks}</div>
            </div>
          </div>
        </Card>

        <Card title={bi("Recent Dataset Uploads & Analysis Jobs", "हाल के डेटासेट अपलोड एवं विश्लेषण कार्य")}>
          <ul className="divide-y divide-slate-100 text-xs">
            {data.recent_uploads.map((u) => (
              <li key={u.id} className="flex items-center justify-between py-2">
                <div>
                  <span className="font-semibold text-slate-900">{u.filename}</span>
                  <div className="text-slate-500">{u.processed_rows} rows · {u.pii_redactions} PII redacted</div>
                </div>
                <Badge variant="emerald">{u.status}</Badge>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  );
};
