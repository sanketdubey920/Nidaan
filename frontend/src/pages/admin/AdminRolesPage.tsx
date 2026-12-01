import React, { useCallback, useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useLang } from "../../context/LangContext";
import { Badge, Card, EmptyState, ErrorState, PageHeader, SkeletonBlock } from "../../components/UI";

interface RoleItem {
  id: number;
  name: string;
  description: string;
  permissions: string[];
  user_count: number;
}

export const AdminRolesPage: React.FC = () => {
  const { bi } = useLang();
  const [roles, setRoles] = useState<RoleItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    api
      .get<RoleItem[]>("/admin/roles")
      .then((res) => setRoles(res.data))
      .catch(() => setError(bi("Unable to load RBAC role matrix.", "RBAC भूमिका मैट्रिक्स लोड करने में असमर्थ।")))
      .finally(() => setLoading(false));
  }, [bi]);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) return <SkeletonBlock rows={4} />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  return (
    <div>
      <PageHeader
        title={bi("Role & Permissions Matrix", "भूमिका एवं अधिकार मैट्रिक्स")}
        description={bi(
          "Server-enforced Role-Based Access Control (RBAC) permissions across NIDAAN modules.",
          "निदान मॉड्यूल में सर्वर-सत्यापित भूमिका-आधारित अभिगम नियंत्रण (RBAC) अधिकार।"
        )}
      />
      {roles.length === 0 ? (
        <EmptyState
          title={bi("No roles configured", "कोई भूमिका कॉन्फ़िगर नहीं है")}
          message={bi("RBAC roles will appear once initialised in the database.", "डेटाबेस में प्रारंभ होने पर RBAC भूमिकाएं यहां दिखाई देंगी।")}
        />
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          {roles.map((r) => (
            <Card key={r.id} title={r.name} subtitle={bi(`${r.user_count} assigned user(s)`, `${r.user_count} नियुक्त उपयोगकर्ता`)}>
              <p className="mb-3 text-xs text-slate-600">{r.description}</p>
              <div className="flex flex-wrap gap-1.5">
                {r.permissions.map((p) => (
                  <Badge key={p} variant="emerald">{p}</Badge>
                ))}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};
