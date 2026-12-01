import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../lib/api";
import { useLang } from "../context/LangContext";
import { Badge, Card, ErrorState, PageHeader, SkeletonBlock } from "../components/UI";

interface OverviewData {
  kpis: {
    total_complaints: number;
    repeat_complaints: number;
    active_issue_cases: number;
    high_priority_issues: number;
    closure_integrity_score: number | null;
  };
  trends: Array<{ week: string; total: number; repeats: number }>;
  root_cause_distribution: Array<{ cause: string; count: number }>;
  department_complaints: Array<{ department: string; count: number }>;
  recent_issue_cases: Array<{
    issue_id: string;
    title: string;
    district: string;
    department: string;
    priority_score: number;
    status: string;
  }>;
  critical_alerts: Array<{ id: number; title: string; location: string; severity: string }>;
  pending_interventions: Array<{ id: number; title: string; department: string; status: string }>;
  latest_activities: Array<{ id: number; action: string; module: string; created_at: string }>;
  district_summary: Array<{ district: string; complaints: number; repeat_rate: number }>;
  filter_options: {
    departments: string[];
    districts: string[];
    categories: string[];
  };
}

const PIE_COLORS = ["#059669", "#0f172a", "#0284c7", "#d97706", "#dc2626", "#64748b"];

export const OverviewPage: React.FC = () => {
  const { bi } = useLang();
  const [data, setData] = useState<OverviewData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [department, setDepartment] = useState("");
  const [district, setDistrict] = useState("");
  const [category, setCategory] = useState("");
  const [dateFrom, setDateFrom] = useState("");

  const fetchOverview = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<OverviewData>("/dashboard/overview", {
        params: {
          department: department || undefined,
          district: district || undefined,
          category: category || undefined,
          date_from: dateFrom || undefined,
        },
      });
      setData(res.data);
    } catch {
      setError("Failed to load overview analytics from backend API.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void fetchOverview();
  }, [department, district, category, dateFrom]);

  return (
    <div>
      <PageHeader
        title={bi("Overview Intelligence Dashboard", "समग्र विश्लेषण डैशबोर्ड")}
        description={bi(
          "DETECT → DIAGNOSE → PRIORITISE → ACT → VERIFY · Live analytics on de-identified synthetic helpline records.",
          "पहचान → निदान → प्राथमिकता → कार्रवाई → सत्यापन · अनाम कृत्रिम हेल्पलाइन रिकॉर्ड का लाइव विश्लेषण।"
        )}
      />

      {/* Filters */}
      <Card className="mb-6">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label htmlFor="ov-dept" className="block text-xs font-semibold text-slate-600">
              Department
            </label>
            <select
              id="ov-dept"
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            >
              <option value="">All Departments</option>
              {data?.filter_options?.departments.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="ov-dist" className="block text-xs font-semibold text-slate-600">
              District
            </label>
            <select
              id="ov-dist"
              value={district}
              onChange={(e) => setDistrict(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            >
              <option value="">All Districts</option>
              {data?.filter_options?.districts.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="ov-cat" className="block text-xs font-semibold text-slate-600">
              Service Category
            </label>
            <select
              id="ov-cat"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            >
              <option value="">All Categories</option>
              {data?.filter_options?.categories.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="ov-date" className="block text-xs font-semibold text-slate-600">
              From Date
            </label>
            <input
              id="ov-date"
              type="date"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            />
          </div>
        </div>
      </Card>

      {error && <ErrorState message={error} onRetry={() => void fetchOverview()} />}
      {loading && <SkeletonBlock rows={6} />}

      {!loading && data && (
        <>
          {/* 5 KPI Cards */}
          <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
            {[
              { label: "Total Complaints", value: data.kpis.total_complaints },
              { label: "Repeat Complaints", value: data.kpis.repeat_complaints },
              { label: "Active Issue Cases", value: data.kpis.active_issue_cases },
              { label: "High Priority Issues", value: data.kpis.high_priority_issues },
              {
                label: "Closure Integrity Score",
                value:
                  data.kpis.closure_integrity_score !== null
                    ? `${data.kpis.closure_integrity_score}/100`
                    : "N/A",
              },
            ].map((kpi) => (
              <div
                key={kpi.label}
                className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs"
              >
                <div className="text-xs font-medium text-slate-500">{kpi.label}</div>
                <div className="mt-1 text-2xl font-bold text-slate-900">{kpi.value}</div>
              </div>
            ))}
          </div>

          {/* Charts */}
          <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
            <Card title="Complaint & Repeat Trends" subtitle="Weekly volume vs repeat filings">
              <figure aria-label="Weekly complaint and repeat trend chart">
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={data.trends}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="week" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend />
                      <Line type="monotone" dataKey="total" name="Total" stroke="#0f172a" strokeWidth={2} />
                      <Line type="monotone" dataKey="repeats" name="Repeats" stroke="#059669" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
                <figcaption className="sr-only">
                  Weekly complaint trend covering {data.trends.length} periods.
                </figcaption>
              </figure>
              <details className="mt-2 text-xs text-slate-700">
                <summary className="cursor-pointer font-semibold text-emerald-800 hover:underline">
                  {bi("View chart data table", "चार्ट डेटा तालिका देखें")}
                </summary>
                <table className="mt-2 w-full text-left">
                  <thead>
                    <tr className="border-b border-slate-200">
                      <th scope="col" className="py-1 pr-3">Week</th>
                      <th scope="col" className="py-1 pr-3">Total</th>
                      <th scope="col" className="py-1">Repeats</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.trends.map((t) => (
                      <tr key={t.week} className="border-b border-slate-100">
                        <td className="py-1 pr-3">{t.week}</td>
                        <td className="py-1 pr-3">{t.total}</td>
                        <td className="py-1">{t.repeats}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </details>
            </Card>

            <Card title="Root Cause Distribution" subtitle="Six-category taxonomy across Issue Cases">
              <figure aria-label="Root cause distribution pie chart">
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={data.root_cause_distribution}
                        dataKey="count"
                        nameKey="cause"
                        cx="50%"
                        cy="50%"
                        outerRadius={80}
                        label
                      >
                        {data.root_cause_distribution.map((_, idx) => (
                          <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip />
                      <Legend />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
                <figcaption className="sr-only">
                  Root cause distribution across {data.root_cause_distribution.length} taxonomy categories.
                </figcaption>
              </figure>
              <details className="mt-2 text-xs text-slate-700">
                <summary className="cursor-pointer font-semibold text-emerald-800 hover:underline">
                  {bi("View chart data table", "चार्ट डेटा तालिका देखें")}
                </summary>
                <table className="mt-2 w-full text-left">
                  <thead>
                    <tr className="border-b border-slate-200">
                      <th scope="col" className="py-1 pr-3">Cause Category</th>
                      <th scope="col" className="py-1">Cases</th>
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

            <Card title="Department-wise Complaints" subtitle="Distribution across participating departments">
              <figure aria-label="Department-wise complaints bar chart">
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.department_complaints}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="department" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="count" name="Complaints" fill="#047857" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
                <figcaption className="sr-only">
                  Department complaint distribution across {data.department_complaints.length} departments.
                </figcaption>
              </figure>
              <details className="mt-2 text-xs text-slate-700">
                <summary className="cursor-pointer font-semibold text-emerald-800 hover:underline">
                  {bi("View chart data table", "चार्ट डेटा तालिका देखें")}
                </summary>
                <table className="mt-2 w-full text-left">
                  <thead>
                    <tr className="border-b border-slate-200">
                      <th scope="col" className="py-1 pr-3">Department</th>
                      <th scope="col" className="py-1">Complaints</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.department_complaints.map((d) => (
                      <tr key={d.department} className="border-b border-slate-100">
                        <td className="py-1 pr-3">{d.department}</td>
                        <td className="py-1">{d.count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </details>
            </Card>

            <Card
              title="Madhya Pradesh Synthetic District Overview"
              action={
                <Link to="/geographic" className="text-xs font-semibold text-emerald-700 hover:underline">
                  Open Interactive Map &rarr;
                </Link>
              }
            >
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500">
                      <th scope="col" className="py-2">District</th>
                      <th scope="col" className="py-2">Complaints</th>
                      <th scope="col" className="py-2">Repeat Rate</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.district_summary.map((d) => (
                      <tr key={d.district} className="border-b border-slate-100">
                        <td className="py-2 font-medium text-slate-900">{d.district}</td>
                        <td className="py-2">{d.complaints}</td>
                        <td className="py-2">{(d.repeat_rate * 100).toFixed(1)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>

          {/* Lower Lists */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <Card
              title="Recent Priority Issue Cases"
              action={
                <Link to="/issue-cases" className="text-xs font-semibold text-emerald-700 hover:underline">
                  View all &rarr;
                </Link>
              }
            >
              <ul className="divide-y divide-slate-100 text-sm">
                {data.recent_issue_cases.map((ic) => (
                  <li key={ic.issue_id} className="flex items-center justify-between py-2.5">
                    <div>
                      <Link
                        to={`/issue-cases/${ic.issue_id}`}
                        className="font-medium text-slate-900 hover:text-emerald-700"
                      >
                        {ic.issue_id} · {ic.title}
                      </Link>
                      <div className="text-xs text-slate-500">
                        {ic.district} · {ic.department}
                      </div>
                    </div>
                    <Badge variant="emerald">P: {ic.priority_score}</Badge>
                  </li>
                ))}
              </ul>
            </Card>

            <Card
              title="Critical Alerts & Pending Interventions"
              action={
                <Link to="/early-warnings" className="text-xs font-semibold text-emerald-700 hover:underline">
                  Alerts &rarr;
                </Link>
              }
            >
              <div className="space-y-2.5 text-sm">
                {data.critical_alerts.map((a) => (
                  <div
                    key={a.id}
                    className="flex items-center justify-between rounded-lg border border-amber-200 bg-amber-50 px-3 py-2"
                  >
                    <div>
                      <div className="font-medium text-amber-950">{a.title}</div>
                      <div className="text-xs text-amber-800">{a.location}</div>
                    </div>
                    <Badge variant="amber">{a.severity}</Badge>
                  </div>
                ))}
                {data.pending_interventions.map((iv) => (
                  <div
                    key={iv.id}
                    className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2"
                  >
                    <div>
                      <div className="font-medium text-slate-900">{iv.title}</div>
                      <div className="text-xs text-slate-500">{iv.department}</div>
                    </div>
                    <Badge variant="blue">{iv.status}</Badge>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
};
