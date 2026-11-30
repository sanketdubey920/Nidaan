import React, { useEffect, useState } from "react";
import { Download, Printer } from "lucide-react";
import { api } from "../lib/api";
import { useLang } from "../context/LangContext";
import { Badge, Card, ErrorState, PageHeader, SkeletonBlock } from "../components/UI";

interface ReportsSummary {
  report_types: string[];
  monday_brief: {
    generated_at: string;
    top_cases: Array<{
      issue_id: string;
      title: string;
      ward: string;
      department: string;
      priority_score: number;
    }>;
    active_alerts: Array<{ title: string; location: string; severity: string }>;
  };
}

export const ReportsPage: React.FC = () => {
  const { bi } = useLang();
  const [summary, setSummary] = useState<ReportsSummary | null>(null);
  const [reportType, setReportType] = useState("Weekly Report");
  const [department, setDepartment] = useState("");
  const [generatedRows, setGeneratedRows] = useState<Array<Record<string, string>>>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<ReportsSummary>("/reports")
      .then((res) => setSummary(res.data))
      .catch(() => setError("Failed to load reports summary."))
      .finally(() => setLoading(false));
  }, []);

  const handleGenerate = async () => {
    try {
      const res = await api.post<{ rows: Array<Record<string, string>> }>("/reports/generate", {
        report_type: reportType,
        department: department || undefined,
      });
      setGeneratedRows(res.data.rows);
    } catch {
      setError("Failed to generate report.");
    }
  };

  const downloadCsv = () => {
    if (generatedRows.length === 0) return;
    const headers = Object.keys(generatedRows[0]);
    const csv = [
      headers.join(","),
      ...generatedRows.map((r) => headers.map((h) => JSON.stringify(r[h] ?? "")).join(",")),
    ].join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `nidaan_${reportType.toLowerCase().replace(/\s+/g, "_")}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) return <SkeletonBlock rows={5} />;
  if (error || !summary) return <ErrorState message={error ?? "No data"} />;

  return (
    <div>
      <PageHeader
        title={bi("Reports & Monday Brief", "रिपोर्ट एवं सोमवार संक्षिप्त")}
        description={bi(
          "Generate operational reports (CSV / Print-PDF) and review the executive Monday Brief.",
          "संचालन रिपोर्ट (CSV / प्रिंट-PDF) बनाएं और साप्ताहिक सोमवार संक्षिप्त रिपोर्ट देखें।"
        )}
        actions={
          <button
            type="button"
            onClick={() => window.print()}
            className="no-print inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Printer className="h-4 w-4" /> Print / Save PDF
          </button>
        }
      />

      <Card title="Monday Brief (Weekly Executive Summary)" className="mb-6">
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wide text-slate-500">Top 5 Priority Issue Cases</h3>
            <ul className="mt-2 divide-y divide-slate-100 text-xs">
              {summary.monday_brief.top_cases.map((c) => (
                <li key={c.issue_id} className="flex items-center justify-between py-2">
                  <span>
                    <strong>{c.issue_id}</strong> · {c.title} ({c.ward})
                  </span>
                  <Badge variant="emerald">{c.priority_score}</Badge>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wide text-slate-500">Active Alerts</h3>
            <ul className="mt-2 space-y-2 text-xs">
              {summary.monday_brief.active_alerts.map((a, idx) => (
                <li key={idx} className="rounded border border-amber-200 bg-amber-50 px-3 py-2">
                  <strong>{a.title}</strong> — {a.location} ({a.severity})
                </li>
              ))}
            </ul>
          </div>
        </div>
      </Card>

      <Card title="Custom Report Generator" className="no-print">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <div>
            <label htmlFor="rep-type" className="block text-xs font-semibold text-slate-600">Report Type</label>
            <select
              id="rep-type"
              value={reportType}
              onChange={(e) => setReportType(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            >
              {summary.report_types.map((rt) => (
                <option key={rt} value={rt}>{rt}</option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="rep-dept" className="block text-xs font-semibold text-slate-600">Department Filter</label>
            <select
              id="rep-dept"
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            >
              <option value="">All Departments</option>
              <option value="Public Health Engineering">Public Health Engineering</option>
              <option value="Energy">Energy</option>
              <option value="Urban Administration">Urban Administration</option>
            </select>
          </div>
          <div className="flex items-end gap-2">
            <button
              type="button"
              onClick={() => void handleGenerate()}
              className="rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700"
            >
              Generate Report
            </button>
            {generatedRows.length > 0 && (
              <button
                type="button"
                onClick={downloadCsv}
                className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-3 py-2 text-xs font-semibold text-white"
              >
                <Download className="h-3.5 w-3.5" /> CSV ({generatedRows.length})
              </button>
            )}
          </div>
        </div>
      </Card>
    </div>
  );
};
