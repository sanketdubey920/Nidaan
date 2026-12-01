import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useLang } from "../context/LangContext";
import { Badge, Card, EmptyState, ErrorState, PageHeader, SkeletonBlock } from "../components/UI";
import type { IssueCaseResponse } from "../types/domain";
import { priorityBadgeVariant } from "../utils/badges";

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
              { label: bi("Total Issue Cases", "कुल समस्या प्रकरण"), value: data.summary.total },
              { label: bi("High / Critical Priority", "उच्च / गंभीर प्राथमिकता"), value: data.summary.high_priority },
              { label: bi("Under Investigation", "जांच के अधीन"), value: data.summary.under_investigation },
              { label: bi("Resolved Issues", "समाधान किए गए प्रकरण"), value: data.summary.resolved },
            ].map((s) => (
              <div key={s.label} className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
                <div className="text-xs font-medium text-slate-500">{s.label}</div>
                <div className="mt-1 text-2xl font-bold text-slate-900">{s.value}</div>
              </div>
            ))}
          </div>

          {data.items.length === 0 ? (
            <EmptyState
              title={bi("No Issue Cases", "कोई समस्या प्रकरण नहीं")}
              message={bi(
                "No clusters meet the 3-distinct-complainant threshold.",
                "कोई भी समूह 3-विशिष्ट-शिकायतकर्ता सीमा को पूरा नहीं करता।"
              )}
            />
          ) : (
            <Card>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500">
                      <th scope="col" className="py-2.5 pr-3">{bi("Issue ID", "प्रकरण आईडी")}</th>
                      <th scope="col" className="py-2.5 pr-3">{bi("Issue Title", "प्रकरण शीर्षक")}</th>
                      <th scope="col" className="py-2.5 pr-3">{bi("Department", "विभाग")}</th>
                      <th scope="col" className="py-2.5 pr-3">{bi("District / Location", "जिला / स्थान")}</th>
                      <th scope="col" className="py-2.5 pr-3">{bi("Complaints", "शिकायतें")}</th>
                      <th scope="col" className="py-2.5 pr-3">{bi("Priority", "प्राथमिकता")}</th>
                      <th scope="col" className="py-2.5 pr-3">{bi("Status", "स्थिति")}</th>
                      <th scope="col" className="py-2.5">{bi("Created Date", "निर्माण तिथि")}</th>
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
                          <Badge variant={priorityBadgeVariant(ic.priority)}>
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
