import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useLang } from "../context/LangContext";
import { Badge, Card, EmptyState, ErrorState, PageHeader, SkeletonBlock } from "../components/UI";

interface AlertItem {
  id: number;
  title: string;
  severity: string;
  location: string;
  department: string;
  service_category: string;
  complaint_increase_pct: number;
  related_issue_id: string | null;
  status: string;
  acknowledged_by: string | null;
  detection_date: string;
}

export const EarlyWarningsPage: React.FC = () => {
  const { hasRole } = useAuth();
  const { bi } = useLang();
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<AlertItem[]>("/v2/alerts");
      setAlerts(res.data);
    } catch {
      setError("Failed to load Early Warning alerts.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const acknowledge = async (id: number) => {
    try {
      await api.post(`/alerts/${id}/acknowledge`);
      void load();
    } catch {
      setError("Unable to acknowledge alert.");
    }
  };

  return (
    <div>
      <PageHeader
        title={bi("Early Warnings (EWMA & Escalation Radar)", "प्रारंभिक चेतावनी (EWMA एवं एस्केलेशन रडार)")}
        description={bi(
          "Automated anomaly detection flagging unusual complaint surges and multi-ward policy escalations.",
          "असामान्य शिकायत वृद्धि और बहु-वार्ड नीतिगत संकेतों की स्वचालित पहचान।"
        )}
      />

      {error && <ErrorState message={error} onRetry={() => void load()} />}
      {loading && <SkeletonBlock rows={5} />}

      {!loading && alerts.length === 0 && (
        <EmptyState title="No Active Alerts" message="All ward and service volumes are within EWMA control limits." />
      )}

      {!loading && alerts.length > 0 && (
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th className="py-2.5 pr-3">Alert Title</th>
                  <th className="py-2.5 pr-3">Severity</th>
                  <th className="py-2.5 pr-3">Location</th>
                  <th className="py-2.5 pr-3">Department / Service</th>
                  <th className="py-2.5 pr-3">Signal %</th>
                  <th className="py-2.5 pr-3">Detected</th>
                  <th className="py-2.5 pr-3">Status</th>
                  <th className="py-2.5">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {alerts.map((a) => (
                  <tr key={a.id}>
                    <td className="py-2.5 pr-3 font-semibold text-slate-900">
                      {a.title}
                      {a.related_issue_id && (
                        <div>
                          <Link to={`/issue-cases/${a.related_issue_id}`} className="text-[11px] text-emerald-700 hover:underline">
                            Related: {a.related_issue_id}
                          </Link>
                        </div>
                      )}
                    </td>
                    <td className="py-2.5 pr-3">
                      <Badge variant={a.severity === "Critical" ? "red" : "amber"}>{a.severity}</Badge>
                    </td>
                    <td className="py-2.5 pr-3">{a.location}</td>
                    <td className="py-2.5 pr-3">{a.department} ({a.service_category})</td>
                    <td className="py-2.5 pr-3">+{a.complaint_increase_pct}%</td>
                    <td className="py-2.5 pr-3">{a.detection_date}</td>
                    <td className="py-2.5 pr-3">
                      <Badge variant={a.status === "Active" ? "amber" : "emerald"}>{a.status}</Badge>
                    </td>
                    <td className="py-2.5">
                      {a.status === "Active" && hasRole("Administrator", "Department Official") ? (
                        <button
                          type="button"
                          onClick={() => void acknowledge(a.id)}
                          className="rounded bg-emerald-600 px-2.5 py-1 font-semibold text-white hover:bg-emerald-700"
                        >
                          Acknowledge
                        </button>
                      ) : (
                        <span className="text-slate-400">{a.acknowledged_by ?? "—"}</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
};
