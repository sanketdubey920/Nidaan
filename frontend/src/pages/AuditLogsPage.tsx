import React, { useEffect, useState } from "react";
import { api } from "../lib/api";
import { useLang } from "../context/LangContext";
import { Badge, Card, ErrorState, PageHeader, SkeletonBlock } from "../components/UI";

interface AuditLogItem {
  id: number;
  actor: string;
  action: string;
  module: string;
  entity_id: string;
  changes_summary: string;
  created_at: string;
}

export const AuditLogsPage: React.FC = () => {
  const { bi } = useLang();
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<AuditLogItem[]>("/audit-logs")
      .then((res) => setLogs(res.data))
      .catch(() => setError("Failed to load audit logs."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <SkeletonBlock rows={5} />;
  if (error) return <ErrorState message={error} />;

  return (
    <div>
      <PageHeader
        title={bi("Audit Logs", "ऑडिट लॉग")}
        description={bi(
          "Append-only, PII-free activity log of logins, uploads, root-cause verifications, alerts, and interventions.",
          "लॉगिन, अपलोड, मूल-कारण सत्यापन, अलर्ट और हस्तक्षेपों का पीआईआई-मुक्त गतिविधि लॉग।"
        )}
      />
      <Card>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th scope="col" className="py-2 pr-3">Timestamp (UTC)</th>
                <th scope="col" className="py-2 pr-3">User</th>
                <th scope="col" className="py-2 pr-3">Module</th>
                <th scope="col" className="py-2 pr-3">Action</th>
                <th scope="col" className="py-2 pr-3">Entity</th>
                <th scope="col" className="py-2">Summary</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {logs.map((l) => (
                <tr key={l.id}>
                  <td className="py-2 pr-3 text-slate-500">{l.created_at.slice(0, 19).replace("T", " ")}</td>
                  <td className="py-2 pr-3 font-medium">{l.actor}</td>
                  <td className="py-2 pr-3"><Badge variant="slate">{l.module}</Badge></td>
                  <td className="py-2 pr-3 font-semibold text-slate-900">{l.action}</td>
                  <td className="py-2 pr-3">{l.entity_id}</td>
                  <td className="py-2 text-slate-600">{l.changes_summary}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
