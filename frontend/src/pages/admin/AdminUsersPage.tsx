import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { api } from "../../lib/api";
import { useLang } from "../../context/LangContext";
import { Badge, Card, ErrorState, PageHeader, SkeletonBlock } from "../../components/UI";

interface AdminUser {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: string;
  department: string | null;
  is_active: boolean;
}

export const AdminUsersPage: React.FC = () => {
  const { bi } = useLang();
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [q, setQ] = useState("");
  const [roleFilter, setRoleFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showAdd, setShowAdd] = useState(false);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [roleName, setRoleName] = useState("Analyst");
  const [dept, setDept] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.get<AdminUser[]>("/admin/users", {
        params: { q: q || undefined, role: roleFilter || undefined },
      });
      setUsers(res.data);
    } catch {
      setError("Failed to load users.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [roleFilter]);

  const createUser = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/admin/users", {
        username: email.trim(),
        email: email.trim(),
        full_name: fullName.trim(),
        password,
        role_name: roleName,
        department: dept || null,
      });
      setShowAdd(false);
      setFullName("");
      setEmail("");
      setPassword("");
      void load();
    } catch {
      setError("Unable to create user.");
    }
  };

  const toggleActive = async (u: AdminUser) => {
    await api.patch(`/admin/users/${u.id}`, { is_active: !u.is_active });
    void load();
  };

  return (
    <div>
      <PageHeader
        title={bi("User Management", "उपयोगकर्ता प्रबंधन")}
        description={bi(
          "Create accounts, assign roles/departments, activate or deactivate users, and search accounts.",
          "खाते बनाएं, भूमिका/विभाग आवंटित करें, उपयोगकर्ता सक्रिय/निष्क्रिय करें और खाते खोजें।"
        )}
        actions={
          <button
            type="button"
            onClick={() => setShowAdd((s) => !s)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-emerald-700"
          >
            <Plus className="h-4 w-4" /> Create User
          </button>
        }
      />

      {showAdd && (
        <Card title="Register New User" className="mb-6">
          <form onSubmit={(e) => void createUser(e)} className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <input
              type="text"
              required
              placeholder="Full Name"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            />
            <input
              type="email"
              required
              placeholder="Email / Username"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            />
            <input
              type="password"
              required
              minLength={6}
              placeholder="Initial Password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            />
            <select
              value={roleName}
              onChange={(e) => setRoleName(e.target.value)}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            >
              <option value="Administrator">Administrator</option>
              <option value="Department Official">Department Official</option>
              <option value="Analyst">Analyst</option>
            </select>
            <input
              type="text"
              placeholder="Department (for Official)"
              value={dept}
              onChange={(e) => setDept(e.target.value)}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            />
            <button type="submit" className="rounded-lg bg-slate-900 px-4 py-1.5 text-xs font-semibold text-white">
              Save User
            </button>
          </form>
        </Card>
      )}

      <Card className="mb-6">
        <div className="flex flex-wrap gap-3">
          <input
            type="text"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search name or email..."
            className="w-64 rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
          />
          <button
            type="button"
            onClick={() => void load()}
            className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white"
          >
            Search
          </button>
          <select
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
            className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
          >
            <option value="">All Roles</option>
            <option value="Administrator">Administrator</option>
            <option value="Department Official">Department Official</option>
            <option value="Analyst">Analyst</option>
          </select>
        </div>
      </Card>

      {error && <ErrorState message={error} />}
      {loading && <SkeletonBlock rows={4} />}
      {!loading && (
        <Card>
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2 pr-3">Name</th>
                <th className="py-2 pr-3">Email</th>
                <th className="py-2 pr-3">Role</th>
                <th className="py-2 pr-3">Department</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-2 pr-3 font-semibold">{u.full_name}</td>
                  <td className="py-2 pr-3">{u.email}</td>
                  <td className="py-2 pr-3"><Badge variant="blue">{u.role}</Badge></td>
                  <td className="py-2 pr-3">{u.department ?? "—"}</td>
                  <td className="py-2 pr-3">
                    <Badge variant={u.is_active ? "emerald" : "red"}>
                      {u.is_active ? "Active" : "Inactive"}
                    </Badge>
                  </td>
                  <td className="py-2">
                    <button
                      type="button"
                      onClick={() => void toggleActive(u)}
                      className="font-semibold text-emerald-700 hover:underline"
                    >
                      {u.is_active ? "Deactivate" : "Activate"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
};
