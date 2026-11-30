import React, { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useLang } from "../../context/LangContext";
import { Badge, Card, PageHeader, SkeletonBlock } from "../../components/UI";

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

  useEffect(() => {
    api
      .get<RoleItem[]>("/admin/roles")
      .then((res) => setRoles(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <SkeletonBlock rows={4} />;

  return (
    <div>
      <PageHeader
        title={bi("Role & Permissions Matrix", "भूमिका एवं अधिकार मैट्रिक्स")}
        description={bi(
          "Server-enforced Role-Based Access Control (RBAC) permissions across NIDAAN modules.",
          "निदान मॉड्यूल में सर्वर-सत्यापित भूमिका-आधारित अभिगम नियंत्रण (RBAC) अधिकार।"
        )}
      />
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {roles.map((r) => (
          <Card key={r.id} title={r.name} subtitle={`${r.user_count} assigned user(s)`}>
            <p className="mb-3 text-xs text-slate-600">{r.description}</p>
            <div className="flex flex-wrap gap-1.5">
              {r.permissions.map((p) => (
                <Badge key={p} variant="emerald">{p}</Badge>
              ))}
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
};
