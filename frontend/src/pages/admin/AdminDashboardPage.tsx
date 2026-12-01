import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../../lib/api";
import { useLang } from "../../context/LangContext";
import { Badge, Card, ErrorState, PageHeader, SkeletonBlock } from "../../components/UI";

interface AdminOverview {
  kpis: {
    total_users: number;
    active_users: number;
    registered_departments: number;
    total_complaints: number;
    active_issue_cases: number;
    system_status: string;
  };
  department_overview: Array<{ id: number; name: string; code: string; records: number; data_available: boolean }>;
  data_processing: {
    uploaded_datasets: number;
    processed_records: number;
    failed_records: number;
    queue_size: number;
  };
  recent_activity: Array<{
    id: number;
    actor: string;
    action: string;
    module: string;
    summary: string;
    created_at: string;
  }>;
  security_events_count: number;
  platform_health: {
    backend_status: string;
    database_connectivity: string;
    api_health: string;
    background_processing: string;
  };
}

export const AdminDashboardPage: React.FC = () => {
  const { bi } = useLang();
  const [data, setData] = useState<AdminOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<AdminOverview>("/admin/overview")
      .then((res) => setData(res.data))
      .catch(() => setError("Failed to load Administrator governance overview."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <SkeletonBlock rows={6} />;
  if (error || !data) return <ErrorState message={error ?? "No data"} />;

  return (
    <div>
      <PageHeader
        title={bi("Platform Governance Overview (Administrator)", "प्लेटफॉर्म शासन अवलोकन (प्रशासक)")}
        description={bi(
          "Executive oversight of registered users, departments, dataset processing, security events, and system health.",
          "पंजीकृत उपयोगकर्ताओं, विभागों, डेटासेट प्रोसेसिंग, सुरक्षा घटनाओं और सिस्टम स्वास्थ्य की समग्र निगरानी।"
        )}
      />

      <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-6">
        {[
          { label: bi("Total Users", "कुल उपयोगकर्ता"), value: data.kpis.total_users },
          { label: bi("Active Users", "सक्रिय उपयोगकर्ता"), value: data.kpis.active_users },
          { label: bi("Departments", "विभाग"), value: data.kpis.registered_departments },
          { label: bi("Platform Records", "कुल शिकायत रिकॉर्ड"), value: data.kpis.total_complaints },
          { label: bi("Active Issue Cases", "सक्रिय समस्या प्रकरण"), value: data.kpis.active_issue_cases },
          { label: bi("System Status", "सिस्टम स्थिति"), value: data.kpis.system_status },
        ].map((k) => (
          <div key={k.label} className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="text-xs font-medium text-slate-500">{k.label}</div>
            <div className="mt-1 text-xl font-bold text-slate-900">{k.value}</div>
          </div>
        ))}
      </div>

      <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card title={bi("Department Data Availability & Activity", "विभाग डेटा उपलब्धता एवं गतिविधि")}>
          <figure aria-label={bi("Department records bar chart", "विभाग रिकॉर्ड बार चार्ट")}>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.department_overview}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="code" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="records" name={bi("Records", "रिकॉर्ड")} fill="#047857" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <figcaption className="sr-only">
              Department records across {data.department_overview.length} departments.
            </figcaption>
          </figure>
          <details className="mt-2 text-xs text-slate-700">
            <summary className="cursor-pointer font-semibold text-emerald-800 hover:underline">
              {bi("View chart data table", "चार्ट डेटा तालिका देखें")}
            </summary>
            <table className="mt-2 w-full text-left">
              <thead>
                <tr className="border-b border-slate-200">
                  <th scope="col" className="py-1 pr-3">{bi("Department", "विभाग")}</th>
                  <th scope="col" className="py-1">{bi("Records", "रिकॉर्ड")}</th>
                </tr>
              </thead>
              <tbody>
                {data.department_overview.map((d) => (
                  <tr key={d.id} className="border-b border-slate-100">
                    <td className="py-1 pr-3">{d.name} ({d.code})</td>
                    <td className="py-1">{d.records}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </details>
        </Card>

        <Card title={bi("Platform Health & Data Processing", "प्लेटफॉर्म स्वास्थ्य एवं डेटा प्रोसेसिंग")}>
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div className="rounded-lg border border-slate-200 p-3">
              <div className="text-slate-500">{bi("Backend Status", "बैकएंड स्थिति")}</div>
              <div className="mt-1 font-bold text-emerald-700">{data.platform_health.backend_status}</div>
            </div>
            <div className="rounded-lg border border-slate-200 p-3">
              <div className="text-slate-500">{bi("Database Connectivity", "डेटाबेस कनेक्टिविटी")}</div>
              <div className="mt-1 font-bold text-emerald-700">{data.platform_health.database_connectivity}</div>
            </div>
            <div className="rounded-lg border border-slate-200 p-3">
              <div className="text-slate-500">{bi("Uploaded Datasets", "अपलोड किए गए डेटासेट")}</div>
              <div className="mt-1 font-bold text-slate-900">{data.data_processing.uploaded_datasets}</div>
            </div>
            <div className="rounded-lg border border-slate-200 p-3">
              <div className="text-slate-500">{bi("Processed / Failed", "प्रोसेस्ड / विफल")}</div>
              <div className="mt-1 font-bold text-slate-900">
                {data.data_processing.processed_records} / {data.data_processing.failed_records}
              </div>
            </div>
          </div>
        </Card>
      </div>

      <Card title={bi(`Recent System & Security Activity (${data.security_events_count} auth events)`, `हाल की सिस्टम एवं सुरक्षा गतिविधि (${data.security_events_count} लॉगिन घटनाएं)`)}>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th scope="col" className="py-2 pr-3">{bi("Actor", "उपयोगकर्ता")}</th>
                <th scope="col" className="py-2 pr-3">{bi("Module", "मॉड्यूल")}</th>
                <th scope="col" className="py-2 pr-3">{bi("Action", "कार्रवाई")}</th>
                <th scope="col" className="py-2 pr-3">{bi("Summary", "सारांश")}</th>
                <th scope="col" className="py-2">{bi("Time", "समय")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.recent_activity.map((a) => (
                <tr key={a.id}>
                  <td className="py-2 pr-3 font-medium">{a.actor}</td>
                  <td className="py-2 pr-3"><Badge variant="slate">{a.module}</Badge></td>
                  <td className="py-2 pr-3 font-semibold">{a.action}</td>
                  <td className="py-2 pr-3 text-slate-600">{a.summary}</td>
                  <td className="py-2 text-slate-500">{a.created_at.slice(0, 19).replace("T", " ")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
