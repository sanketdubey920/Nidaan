import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../lib/api";
import { useLang } from "../context/LangContext";
import { Badge, Card, ErrorState, PageHeader, SkeletonBlock } from "../components/UI";

interface RepeatData {
  summary: {
    total_repeat_complaints: number;
    boomerang_complaints: number;
    repeat_percentage: number;
  };
  affected_districts: Array<{ district: string; count: number }>;
  affected_services: Array<{ service: string; count: number }>;
  relationships: Array<{
    id: number;
    original_complaint_id: string;
    repeat_complaint_id: string;
    ward: string;
    service_category: string;
    days_after_closure: number;
    similarity: number;
    is_boomerang: boolean;
    original_text: string;
    repeat_text: string;
  }>;
}

export const RepeatComplaintsPage: React.FC = () => {
  const { bi } = useLang();
  const [data, setData] = useState<RepeatData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<RepeatData>("/repeat-complaints")
      .then((res) => setData(res.data))
      .catch(() => setError("Failed to load repeat complaint analytics."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <SkeletonBlock rows={6} />;
  if (error || !data) return <ErrorState message={error ?? "No data"} />;

  return (
    <div>
      <PageHeader
        title={bi("Repeat & Boomerang Complaints", "पुनरावृत्ति एवं बूमरैंग शिकायतें")}
        description={bi(
          "Tracks complaints recurring within 30 days of a RESOLVED closure in the same ward and service.",
          "एक ही वार्ड और सेवा में समाधान के 30 दिनों के भीतर पुनः आने वाली शिकायतों की ट्रैकिंग।"
        )}
      />

      <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-xs text-slate-500">Total Repeat Links</div>
          <div className="mt-1 text-2xl font-bold text-slate-900">{data.summary.total_repeat_complaints}</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-xs text-slate-500">Boomerang Complaints (&le;30d)</div>
          <div className="mt-1 text-2xl font-bold text-amber-700">{data.summary.boomerang_complaints}</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-xs text-slate-500">Repeat Complaint Rate</div>
          <div className="mt-1 text-2xl font-bold text-slate-900">{data.summary.repeat_percentage}%</div>
        </div>
      </div>

      <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card title="Most Affected Districts">
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.affected_districts}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="district" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#059669" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card title="Most Affected Services">
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.affected_services}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="service" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#0f172a" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      <Card title="Original → Repeat Complaint Relationships">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th scope="col" className="py-2 pr-3">Original ID</th>
                <th scope="col" className="py-2 pr-3">Repeat ID</th>
                <th scope="col" className="py-2 pr-3">Ward / Service</th>
                <th scope="col" className="py-2 pr-3">Days After Closure</th>
                <th scope="col" className="py-2 pr-3">Type</th>
                <th scope="col" className="py-2">Summary</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.relationships.map((r) => (
                <tr key={r.id}>
                  <td className="py-2 pr-3 font-semibold">{r.original_complaint_id}</td>
                  <td className="py-2 pr-3 font-semibold text-emerald-700">{r.repeat_complaint_id}</td>
                  <td className="py-2 pr-3">{r.ward} · {r.service_category}</td>
                  <td className="py-2 pr-3">{r.days_after_closure}d</td>
                  <td className="py-2 pr-3">
                    <Badge variant={r.is_boomerang ? "amber" : "slate"}>
                      {r.is_boomerang ? "Boomerang" : "Repeat"}
                    </Badge>
                  </td>
                  <td className="py-2 text-slate-600">{r.repeat_text}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
