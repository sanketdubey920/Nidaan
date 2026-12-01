import React, { useEffect, useState } from "react";
import { api } from "../lib/api";
import { type AuthUser, useAuth } from "../context/AuthContext";
import { useLang } from "../context/LangContext";
import { Badge, Card, PageHeader } from "../components/UI";
import { extractApiError } from "../utils/errors";

export const SettingsPage: React.FC = () => {
  const { user, permissions, hasRole, changePassword, refreshSession } = useAuth();
  const { lang, setLang, bi } = useLang();
  const [users, setUsers] = useState<AuthUser[]>([]);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [securityError, setSecurityError] = useState<string | null>(null);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [updatingPassword, setUpdatingPassword] = useState(false);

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
      setSavedMsg(bi("Language preference saved.", "भाषा प्राथमिकता सहेजी गई।"));
    } catch {
      setSavedMsg(bi("Language updated locally.", "भाषा स्थानीय रूप से अपडेट की गई।"));
    }
  };

  const handlePasswordSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSecurityError(null);
    setSavedMsg(null);
    if (newPassword.length < 8) {
      setSecurityError(
        bi(
          "New password must be at least 8 characters.",
          "नया पासवर्ड कम से कम 8 अक्षरों का होना चाहिए।"
        )
      );
      return;
    }
    if (newPassword !== confirmPassword) {
      setSecurityError(
        bi("New password and confirmation do not match.", "नया पासवर्ड और पुष्टि मेल नहीं खाते।")
      );
      return;
    }
    setUpdatingPassword(true);
    try {
      await changePassword(currentPassword, newPassword);
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setSavedMsg(
        bi(
          "Password updated and active session token rotated.",
          "पासवर्ड अपडेट किया गया और सक्रिय सत्र टोकन नवीनीकृत हुआ।"
        )
      );
    } catch (err: unknown) {
      setSecurityError(
        extractApiError(err, bi("Unable to update password.", "पासवर्ड अपडेट करने में असमर्थ।"))
      );
    } finally {
      setUpdatingPassword(false);
    }
  };

  const handleRefreshSession = async () => {
    setSecurityError(null);
    try {
      await refreshSession();
      setSavedMsg(bi("Session JWT rotated securely.", "सत्र JWT सुरक्षित रूप से नवीनीकृत हुआ।"));
    } catch {
      setSecurityError(bi("Failed to rotate session token.", "सत्र टोकन नवीनीकृत करने में विफल।"));
    }
  };

  return (
    <div>
      <PageHeader
        title={bi("Settings & Role Permissions", "सेटिंग्स एवं भूमिका अधिकार")}
        description={bi(
          "Manage profile preferences, password security, session tokens, and RBAC permissions.",
          "प्रोफ़ाइल प्राथमिकताएं, पासवर्ड सुरक्षा, सत्र टोकन और RBAC अधिकार प्रबंधित करें।"
        )}
      />

      {savedMsg && (
        <div
          role="status"
          className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-xs text-emerald-900"
        >
          {savedMsg}
        </div>
      )}

      {securityError && (
        <div
          id="settings-security-error"
          role="alert"
          className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-900"
        >
          {securityError}
        </div>
      )}

      <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card title={bi("Profile & Account", "प्रोफ़ाइल एवं खाता")}>
          <dl className="space-y-2 text-xs">
            <div className="flex justify-between">
              <dt className="text-slate-500">{bi("Full Name", "पूरा नाम")}</dt>
              <dd className="font-semibold text-slate-900">{user?.full_name}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">{bi("Username / Email", "उपयोगकर्ता नाम / ईमेल")}</dt>
              <dd className="font-semibold text-slate-900">{user?.email}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">{bi("Assigned Role", "नियुक्त भूमिका")}</dt>
              <dd>
                <Badge variant="emerald">{user?.role}</Badge>
              </dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">{bi("Department", "विभाग")}</dt>
              <dd className="font-semibold text-slate-900">{user?.department ?? bi("All", "सभी")}</dd>
            </div>
          </dl>
          <div className="mt-4 border-t border-slate-100 pt-3">
            <div className="mb-2 text-xs font-semibold text-slate-600">
              {bi("Granted RBAC Permissions", "प्रदत्त RBAC अधिकार")}
            </div>
            <div className="flex flex-wrap gap-1.5">
              {permissions.map((perm) => (
                <Badge key={perm} variant="slate">
                  {perm}
                </Badge>
              ))}
            </div>
          </div>
        </Card>

        <Card title={bi("Language & Notification Preferences", "भाषा एवं सूचना प्राथमिकताएं")}>
          <div className="space-y-3 text-xs">
            <div>
              <span className="block font-semibold text-slate-700">
                {bi("Interface Language", "इंटरफ़ेस भाषा")}
              </span>
              <div className="mt-2 flex gap-2">
                <button
                  type="button"
                  aria-pressed={lang === "en"}
                  onClick={() => void saveLanguage("en")}
                    className={`min-h-8 rounded-lg px-3 py-1.5 font-semibold ${
                      lang === "en" ? "bg-emerald-700 text-white" : "border border-slate-200 bg-white"
                    }`}
                  >
                    English
                  </button>
                  <button
                    type="button"
                    aria-pressed={lang === "hi"}
                    onClick={() => void saveLanguage("hi")}
                    className={`min-h-8 rounded-lg px-3 py-1.5 font-semibold ${
                      lang === "hi" ? "bg-emerald-700 text-white" : "border border-slate-200 bg-white"
                    }`}
                >
                  हिन्दी (Hindi)
                </button>
              </div>
            </div>
            <div className="border-t border-slate-100 pt-3">
              <span className="block font-semibold text-slate-700">
                {bi("Active Session Security", "सक्रिय सत्र सुरक्षा")}
              </span>
              <button
                type="button"
                onClick={() => void handleRefreshSession()}
                className="mt-2 rounded-lg border border-slate-200 bg-white px-3 py-1.5 font-semibold text-slate-700 hover:bg-slate-50"
              >
                {bi("Rotate Session Token (JWT)", "सत्र टोकन नवीनीकृत करें (JWT)")}
              </button>
            </div>
          </div>
        </Card>
      </div>

      <div className="mb-6">
        <Card title={bi("Change Password", "पासवर्ड बदलें")}>
          <form onSubmit={handlePasswordSubmit} className="grid grid-cols-1 gap-4 text-xs sm:grid-cols-3">
            <div>
              <label htmlFor="sec-cur-pass" className="block font-semibold text-slate-600">
                {bi("Current Password", "वर्तमान पासवर्ड")}
              </label>
              <input
                id="sec-cur-pass"
                type="password"
                required
                aria-invalid={Boolean(securityError)}
                aria-describedby={securityError ? "settings-security-error" : undefined}
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label htmlFor="sec-new-pass" className="block font-semibold text-slate-600">
                {bi("New Password", "नया पासवर्ड")}
              </label>
              <input
                id="sec-new-pass"
                type="password"
                required
                aria-invalid={Boolean(securityError)}
                aria-describedby={securityError ? "settings-security-error" : undefined}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label htmlFor="sec-conf-pass" className="block font-semibold text-slate-600">
                {bi("Confirm Password", "पासवर्ड की पुष्टि करें")}
              </label>
              <input
                id="sec-conf-pass"
                type="password"
                required
                aria-invalid={Boolean(securityError)}
                aria-describedby={securityError ? "settings-security-error" : undefined}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div className="sm:col-span-3">
              <button
                type="submit"
                disabled={updatingPassword}
                className="min-h-9 rounded-lg bg-emerald-700 px-4 py-2 font-semibold text-white hover:bg-emerald-800 disabled:opacity-50"
              >
                {updatingPassword
                  ? bi("Updating...", "अपडेट हो रहा है...")
                  : bi("Update Password", "पासवर्ड अपडेट करें")}
              </button>
            </div>
          </form>
        </Card>
      </div>

      {hasRole("Administrator") && (
        <Card
          title={bi(
            "User Management & RBAC Matrix (Administrator Only)",
            "उपयोगकर्ता प्रबंधन एवं RBAC मैट्रिक्स (केवल प्रशासक)"
          )}
        >
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th scope="col" className="py-2 pr-3">{bi("Name", "नाम")}</th>
                  <th scope="col" className="py-2 pr-3">{bi("Email", "ईमेल")}</th>
                  <th scope="col" className="py-2 pr-3">{bi("Role", "भूमिका")}</th>
                  <th scope="col" className="py-2">{bi("Department", "विभाग")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="py-2 pr-3 font-semibold">{u.full_name}</td>
                    <td className="py-2 pr-3">{u.email}</td>
                    <td className="py-2 pr-3">
                      <Badge variant="blue">{u.role}</Badge>
                    </td>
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
