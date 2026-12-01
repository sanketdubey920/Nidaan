import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { api } from "../../lib/api";
import { useLang } from "../../context/LangContext";
import { Badge, Card, ErrorState, PageHeader, SkeletonBlock } from "../../components/UI";
import { extractApiError } from "../../utils/errors";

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
    setError(null);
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
    } catch (err: unknown) {
      setError(extractApiError(err, bi("Unable to create user.", "उपयोगकर्ता बनाने में असमर्थ।")));
    }
  };

  const toggleActive = async (u: AdminUser) => {
    setError(null);
    try {
      await api.patch(`/admin/users/${u.id}`, { is_active: !u.is_active });
      void load();
    } catch (err: unknown) {
      setError(extractApiError(err, bi("Unable to update user status.", "उपयोगकर्ता स्थिति अपडेट करने में असमर्थ।")));
    }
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
            className="inline-flex min-h-9 items-center gap-1.5 rounded-lg bg-emerald-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-emerald-800"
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
              aria-label="Full Name"
              placeholder="Full Name"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            />
            <input
              type="email"
              required
              aria-label="Email or Username"
              placeholder="Email / Username"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            />
            <input
              type="password"
              required
              minLength={8}
              aria-label={bi("Initial Password (min 8 chars, mixed case + number)", "प्रारंभिक पासवर्ड (न्यूनतम 8 अक्षर)")}
              placeholder={bi("Password (8+ chars, Aa1)", "पासवर्ड (8+ अक्षर, Aa1)")}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            />
            <select
              aria-label="Select Role"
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
              aria-label="Department for Official"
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
            aria-label="Search users by name or email"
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
            aria-label="Filter users by role"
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

      {error && <ErrorState message={error} onRetry={() => void load()} />}
      {loading && <SkeletonBlock rows={4} />}
      {!loading && (
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th scope="col" className="py-2 pr-3">{bi("Name", "नाम")}</th>
                  <th scope="col" className="py-2 pr-3">{bi("Email", "ईमेल")}</th>
                  <th scope="col" className="py-2 pr-3">{bi("Role", "भूमिका")}</th>
                  <th scope="col" className="py-2 pr-3">{bi("Department", "विभाग")}</th>
                  <th scope="col" className="py-2 pr-3">{bi("Status", "स्थिति")}</th>
                  <th scope="col" className="py-2">{bi("Actions", "कार्रवाई")}</th>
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
                        {u.is_active ? bi("Active", "सक्रिय") : bi("Inactive", "निष्क्रिय")}
                      </Badge>
                    </td>
                    <td className="py-2">
                      <button
                        type="button"
                        onClick={() => void toggleActive(u)}
                        className="font-semibold text-emerald-700 hover:underline"
                      >
                        {u.is_active ? bi("Deactivate", "निष्क्रिय करें") : bi("Activate", "सक्रिय करें")}
                      </button>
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
