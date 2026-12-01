import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../lib/api";
import { useLang } from "../context/LangContext";
import { Badge, Card, ErrorState, PageHeader, SkeletonBlock } from "../components/UI";

interface ImpactItem {
  intervention_id: string;
  ward: string;
  control_ward: string;
  description: string;
  pre_treated: number;
  post_treated: number;
  pre_control: number;
  post_control: number;
  did_change: number;
  repeat_reduction_pct: number;
  caveat_label: string;
}

export const ImpactPage: React.FC = () => {
  const { bi } = useLang();
  const [items, setItems] = useState<ImpactItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<ImpactItem[]>("/impact")
      .then((res) => setItems(res.data))
      .catch(() => setError("Failed to load impact verification metrics."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <SkeletonBlock rows={5} />;
  if (error) return <ErrorState message={error} />;

  return (
    <div>
      <PageHeader
        title={bi("Impact Verification (Before / After & DiD)", "प्रभाव सत्यापन (पूर्व / पश्चात एवं DiD)")}
        description={bi(
          "Measures complaint volume changes 8 weeks before and 8 weeks after interventions against matched control wards.",
          "नियंत्रित वार्डों की तुलना में हस्तक्षेप से 8 सप्ताह पहले और 8 सप्ताह बाद शिकायत संख्या में बदलाव का मापन।"
        )}
      />

      <div className="mb-6 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs font-medium text-amber-950">
        Methodological Guardrail: Before/after and Difference-in-Differences (DiD) figures represent observed changes, not proven causal impact.
      </div>

      <Card title="Pre vs Post Treated Ward Volume" className="mb-6">
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={items}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="intervention_id" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="pre_treated" name="Pre-Intervention" fill="#64748b" radius={[4, 4, 0, 0]} />
              <Bar dataKey="post_treated" name="Post-Intervention" fill="#059669" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Card>

      <Card title="Intervention Impact Verification Table">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th scope="col" className="py-2 pr-3">ID</th>
                <th scope="col" className="py-2 pr-3">Treated / Control</th>
                <th scope="col" className="py-2 pr-3">Action</th>
                <th scope="col" className="py-2 pr-3">Treated (Pre → Post)</th>
                <th scope="col" className="py-2 pr-3">Control (Pre → Post)</th>
                <th scope="col" className="py-2 pr-3">DiD Change</th>
                <th scope="col" className="py-2">Caveat</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.map((im) => (
                <tr key={im.intervention_id}>
                  <td className="py-2 pr-3 font-semibold">{im.intervention_id}</td>
                  <td className="py-2 pr-3">{im.ward} vs {im.control_ward}</td>
                  <td className="py-2 pr-3">{im.description}</td>
                  <td className="py-2 pr-3">{im.pre_treated} &rarr; {im.post_treated}</td>
                  <td className="py-2 pr-3">{im.pre_control} &rarr; {im.post_control}</td>
                  <td className="py-2 pr-3">
                    <Badge variant={im.did_change <= 0 ? "emerald" : "amber"}>{im.did_change}</Badge>
                  </td>
                  <td className="py-2 text-slate-500">{im.caveat_label}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
