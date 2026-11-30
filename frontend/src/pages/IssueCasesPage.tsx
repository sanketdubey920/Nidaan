import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useLang } from "../context/LangContext";
import { Badge, Card, EmptyState, ErrorState, PageHeader, SkeletonBlock } from "../components/UI";

interface IssueCaseRow {
  issue_id: string;
  title: string;
  department: string;
  district: string;
  location: string;
  related_complaints: number;
  distinct_complainants: number;
  priority: string;
  priority_score: number;
  status: string;
  symptom_loop: boolean;
  created_date: string;
}

interface IssueCaseResponse {
  summary: {
    total: number;
    high_priority: number;
    under_investigation: number;
    resolved: number;
  };
  items: IssueCaseRow[];
}

export const IssueCasesPage: React.FC = () => {
  const { user } = useAuth();
  const { bi } = useLang();
  const basePath = user?.role === "Department Official" ? "/official" : "/analyst";
  const [data, setData] = useState<IssueCaseResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<IssueCaseResponse>("/issue-cases");
      setData(res.data);
    } catch {
      setError("Failed to load Issue Cases.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  return (
    <div>
      <PageHeader
        title={bi("Issue Cases", "समस्या प्रकरण")}
        description={bi(
          "Clusters of ≥3 distinct complainants reporting sufficiently similar problems within a 45-day window.",
          "45 दिनों में समान समस्या रिपोर्ट करने वाले ≥3 अलग शिकायतकर्ताओं के समूह।"
        )}
      />

      {error && <ErrorState message={error} onRetry={() => void load()} />}
      {loading && <SkeletonBlock rows={6} />}

      {!loading && data && (
        <>
          <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { label: "Total Issue Cases", value: data.summary.total },
              { label: "High / Critical Priority", value: data.summary.high_priority },
              { label: "Under Investigation", value: data.summary.under_investigation },
              { label: "Resolved Issues", value: data.summary.resolved },
            ].map((s) => (
              <div key={s.label} className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
                <div className="text-xs font-medium text-slate-500">{s.label}</div>
                <div className="mt-1 text-2xl font-bold text-slate-900">{s.value}</div>
              </div>
            ))}
          </div>

          {data.items.length === 0 ? (
            <EmptyState title="No Issue Cases" message="No clusters meet the 3-distinct-complainant threshold." />
          ) : (
            <Card>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500">
                      <th className="py-2.5 pr-3">Issue ID</th>
                      <th className="py-2.5 pr-3">Issue Title</th>
                      <th className="py-2.5 pr-3">Department</th>
                      <th className="py-2.5 pr-3">District / Location</th>
                      <th className="py-2.5 pr-3">Complaints</th>
                      <th className="py-2.5 pr-3">Priority</th>
                      <th className="py-2.5 pr-3">Status</th>
                      <th className="py-2.5">Created Date</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {data.items.map((ic) => (
                      <tr key={ic.issue_id} className="hover:bg-slate-50">
                        <td className="py-2.5 pr-3 font-semibold">
                          <Link to={`${basePath}/issue-cases/${ic.issue_id}`} className="text-emerald-700 hover:underline">
                            {ic.issue_id}
                          </Link>
                        </td>
                        <td className="py-2.5 pr-3 font-medium text-slate-900">
                          {ic.title}
                          {ic.symptom_loop && (
                            <span className="ml-2">
                              <Badge variant="red">Symptom-Loop</Badge>
                            </span>
                          )}
                        </td>
                        <td className="py-2.5 pr-3">{ic.department}</td>
                        <td className="py-2.5 pr-3">
                          {ic.district} ({ic.location})
                        </td>
                        <td className="py-2.5 pr-3">
                          {ic.related_complaints} ({ic.distinct_complainants} distinct)
                        </td>
                        <td className="py-2.5 pr-3">
                          <Badge
                            variant={
                              ic.priority === "Critical"
                                ? "red"
                                : ic.priority === "High"
                                ? "amber"
                                : "emerald"
                            }
                          >
                            {ic.priority} ({ic.priority_score})
                          </Badge>
                        </td>
                        <td className="py-2.5 pr-3">{ic.status}</td>
                        <td className="py-2.5">{ic.created_date}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          )}
        </>
      )}
    </div>
  );
};
