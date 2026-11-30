import React, { useEffect, useState } from "react";
import { api } from "../lib/api";
import { type AuthUser, useAuth } from "../context/AuthContext";
import { useLang } from "../context/LangContext";
import { Badge, Card, PageHeader } from "../components/UI";

export const SettingsPage: React.FC = () => {
  const { user, hasRole } = useAuth();
  const { lang, setLang, bi } = useLang();
  const [users, setUsers] = useState<AuthUser[]>([]);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    if (hasRole("Administrator")) {
      api
        .get<AuthUser[]>("/settings/users")
        .then((res) => setUsers(res.data))
        .catch(() => {});
    }
  }, [hasRole]);

  const saveLanguage = async (nextLang: "en" | "hi") => {
    setLang(nextLang);
    try {
      await api.patch("/settings/preferences", { language_pref: nextLang });
      setSavedMsg("Language preference saved.");
    } catch {
      setSavedMsg("Language updated locally.");
    }
  };

  return (
    <div>
      <PageHeader
        title={bi("Settings & Role Permissions", "सेटिंग्स एवं भूमिका अधिकार")}
        description={bi(
          "Manage profile preferences, language settings, and RBAC user governance.",
          "प्रोफ़ाइल प्राथमिकताएं, भाषा सेटिंग्स और RBAC उपयोगकर्ता शासन प्रबंधित करें।"
        )}
      />

      {savedMsg && (
        <div role="status" className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-xs text-emerald-900">
          {savedMsg}
        </div>
      )}

      <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card title="Profile & Account">
          <dl className="space-y-2 text-xs">
            <div className="flex justify-between">
              <dt className="text-slate-500">Full Name</dt>
              <dd className="font-semibold text-slate-900">{user?.full_name}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">Username / Email</dt>
              <dd className="font-semibold text-slate-900">{user?.email}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">Assigned Role</dt>
              <dd><Badge variant="emerald">{user?.role}</Badge></dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">Department</dt>
              <dd className="font-semibold text-slate-900">{user?.department ?? "All"}</dd>
            </div>
          </dl>
        </Card>

        <Card title="Language & Notification Preferences">
          <div className="space-y-3 text-xs">
            <div>
              <span className="block font-semibold text-slate-700">Interface Language</span>
              <div className="mt-2 flex gap-2">
                <button
                  type="button"
                  onClick={() => void saveLanguage("en")}
                  className={`rounded-lg px-3 py-1.5 font-semibold ${
                    lang === "en" ? "bg-emerald-600 text-white" : "border border-slate-200 bg-white"
                  }`}
                >
                  English
                </button>
                <button
                  type="button"
                  onClick={() => void saveLanguage("hi")}
                  className={`rounded-lg px-3 py-1.5 font-semibold ${
                    lang === "hi" ? "bg-emerald-600 text-white" : "border border-slate-200 bg-white"
                  }`}
                >
                  हिन्दी (Hindi)
                </button>
              </div>
            </div>
          </div>
        </Card>
      </div>

      {hasRole("Administrator") && (
        <Card title="User Management & RBAC Matrix (Administrator Only)">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th className="py-2 pr-3">Name</th>
                  <th className="py-2 pr-3">Email</th>
                  <th className="py-2 pr-3">Role</th>
                  <th className="py-2">Department</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="py-2 pr-3 font-semibold">{u.full_name}</td>
                    <td className="py-2 pr-3">{u.email}</td>
                    <td className="py-2 pr-3"><Badge variant="blue">{u.role}</Badge></td>
                    <td className="py-2">{u.department ?? "—"}</td>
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
