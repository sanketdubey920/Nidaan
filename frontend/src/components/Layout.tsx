import React, { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Bell,
  Building2,
  CheckCircle2,
  ClipboardList,
  Database,
  FileBarChart,
  FileText,
  FolderKanban,
  Globe,
  KeyRound,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Repeat,
  Search,
  Server,
  Settings,
  ShieldCheck,
  Sun,
  Upload,
  User,
  Users,
} from "lucide-react";
import { getPortalHome, useAuth } from "../context/AuthContext";
import { useLang } from "../context/LangContext";
import { useTheme } from "../context/ThemeContext";
import { NidaanLogo } from "./NidaanLogo";

export const Layout: React.FC = () => {
  const { user, logout } = useAuth();
  const { lang, setLang, t, bi } = useLang();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [showNotifs, setShowNotifs] = useState(false);

  const role = user?.role ?? "Analyst";

  const navItems =
    role === "Administrator"
      ? [
          { to: "/admin", label: bi("Overview", "अवलोकन"), icon: LayoutDashboard, end: true },
          { to: "/admin/users", label: bi("User Management", "उपयोगकर्ता प्रबंधन"), icon: Users },
          { to: "/admin/departments", label: bi("Department Management", "विभाग प्रबंधन"), icon: Building2 },
          { to: "/admin/roles", label: bi("Role & Permissions", "भूमिका एवं अधिकार"), icon: KeyRound },
          { to: "/admin/datasets", label: bi("Dataset Management", "डेटासेट प्रबंधन"), icon: Database },
          { to: "/admin/analytics", label: bi("Platform Analytics", "प्लेटफॉर्म विश्लेषण"), icon: BarChart3 },
          { to: "/admin/monitoring", label: bi("System Monitoring", "सिस्टम निगरानी"), icon: Server },
          { to: "/admin/audit-logs", label: bi("Audit Logs", "ऑडिट लॉग"), icon: ClipboardList },
          { to: "/admin/notifications", label: bi("Notifications", "सूचनाएं"), icon: Bell },
          { to: "/admin/settings", label: bi("Settings", "सेटिंग्स"), icon: Settings },
        ]
      : role === "Department Official"
      ? [
          { to: "/official", label: bi("Overview", "अवलोकन"), icon: LayoutDashboard, end: true },
          { to: "/official/complaints", label: bi("Department Complaints", "विभागीय शिकायतें"), icon: FileText },
          { to: "/official/issue-cases", label: bi("Issue Cases", "समस्या प्रकरण"), icon: FolderKanban },
          { to: "/official/root-cause", label: bi("Root Cause Review", "मूल कारण समीक्षा"), icon: Activity },
          { to: "/official/repeat-complaints", label: bi("Repeat Complaints", "पुनरावृत्ति शिकायतें"), icon: Repeat },
          { to: "/official/closure-integrity", label: bi("Closure Integrity", "निराकरण गुणवत्ता"), icon: ShieldCheck },
          { to: "/official/geographic", label: bi("Geographic Insights", "भौगोलिक अंतर्दृष्टि"), icon: MapPin },
          { to: "/official/early-warnings", label: bi("Early Warnings", "प्रारंभिक चेतावनी"), icon: AlertTriangle },
          { to: "/official/interventions", label: bi("Intervention Management", "हस्तक्षेप प्रबंधन"), icon: CheckCircle2 },
          { to: "/official/impact", label: bi("Impact Verification", "प्रभाव सत्यापन"), icon: BarChart3 },
          { to: "/official/reports", label: bi("Department Reports", "विभागीय रिपोर्ट"), icon: FileBarChart },
          { to: "/official/notifications", label: bi("Notifications", "सूचनाएं"), icon: Bell },
          { to: "/official/settings", label: bi("Settings", "सेटिंग्स"), icon: Settings },
        ]
      : [
          { to: "/analyst", label: bi("Overview", "अवलोकन"), icon: LayoutDashboard, end: true },
          { to: "/analyst/upload", label: bi("Data Upload", "डेटा अपलोड"), icon: Upload },
          { to: "/analyst/data-quality", label: bi("Data Quality", "डेटा गुणवत्ता"), icon: Database },
          { to: "/analyst/complaints", label: bi("Complaint Analytics", "शिकायत विश्लेषण"), icon: FileText },
          { to: "/analyst/patterns", label: bi("Pattern Detection", "पैटर्न पहचान"), icon: Activity },
          { to: "/analyst/issue-cases", label: bi("Issue Case Analysis", "प्रकरण विश्लेषण"), icon: FolderKanban },
          { to: "/analyst/root-cause", label: bi("Root Cause Intelligence", "मूल कारण बुद्धिमत्ता"), icon: ShieldCheck },
          { to: "/analyst/repeat-complaints", label: bi("Repeat Complaint Analytics", "पुनरावृत्ति विश्लेषण"), icon: Repeat },
          { to: "/analyst/geographic", label: bi("Geographic Intelligence", "भौगोलिक बुद्धिमत्ता"), icon: MapPin },
          { to: "/analyst/early-warnings", label: bi("Early Warning Analytics", "चेतावनी विश्लेषण"), icon: AlertTriangle },
          { to: "/analyst/impact", label: bi("Impact Analytics", "प्रभाव विश्लेषण"), icon: BarChart3 },
          { to: "/analyst/reports", label: bi("Reports & Briefs", "रिपोर्ट एवं संक्षिप्त"), icon: FileBarChart },
          { to: "/analyst/settings", label: bi("Settings", "सेटिंग्स"), icon: Settings },
        ];

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    const base = role === "Department Official" ? "/official/complaints" : role === "Analyst" ? "/analyst/complaints" : "/admin/datasets";
    navigate(`${base}?q=${encodeURIComponent(searchQuery.trim())}`);
  };

  const roleLabel =
    role === "Administrator"
      ? bi("Administrator Portal", "प्रशासक पोर्टल")
      : role === "Department Official"
      ? bi("Department Official Portal", "विभागीय अधिकारी पोर्टल")
      : bi("Analyst Portal", "विश्लेषक पोर्टल");

  return (
    <div className="relative flex min-h-screen bg-slate-50 text-slate-900">
      <img
        src="/images/portal-bg.jpg"
        alt=""
        aria-hidden="true"
        className="pointer-events-none fixed inset-0 z-0 h-full w-full object-cover opacity-80 dark:opacity-20 dark:invert"
      />
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-50 focus:rounded-md focus:bg-emerald-700 focus:px-3 focus:py-2 focus:text-sm focus:font-semibold focus:text-white"
      >
        {bi("Skip to main content", "मुख्य सामग्री पर जाएं")}
      </a>

      {/* Dark Navy Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex flex-col bg-slate-900 text-slate-100 transition-all duration-200 lg:static ${
          collapsed ? "w-16" : "w-64"
        } ${mobileOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"}`}
        aria-label={`${role} Sidebar`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-800 px-4">
          {!collapsed && (
            <NavLink to={getPortalHome(role)}>
              <NidaanLogo size={42} dark />
            </NavLink>
          )}
          <button
            type="button"
            onClick={() => setCollapsed((c) => !c)}
            className="hidden rounded-md p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white lg:inline-flex"
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            aria-expanded={!collapsed}
          >
            {collapsed ? <PanelLeftOpen className="h-4 w-4" /> : <PanelLeftClose className="h-4 w-4" />}
          </button>
        </div>

        {!collapsed && (
          <div className="border-b border-slate-800 px-4 py-2 text-[11px] font-semibold uppercase tracking-wider text-emerald-400">
            {roleLabel}
          </div>
        )}

        <nav className="flex-1 overflow-y-auto px-2.5 py-3 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={Boolean(item.end)}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `flex min-h-9 items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-emerald-700 text-white"
                      : "text-slate-300 hover:bg-slate-800 hover:text-white"
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-slate-800 p-3">
          <button
            type="button"
            onClick={() => {
              void logout().then(() => navigate("/login"));
            }}
            className="flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-slate-300 hover:bg-slate-800 hover:text-white"
          >
            <LogOut className="h-4 w-4 shrink-0" aria-hidden="true" />
            {!collapsed && <span>{t("logout")}</span>}
          </button>
        </div>
      </aside>

      {/* Main Column */}
      <div className="relative z-10 flex flex-1 flex-col min-w-0">
        <div className="border-b border-amber-300 bg-amber-50 px-4 py-1.5 text-center text-xs font-semibold text-amber-900">
          {t("demoBanner")}
        </div>

        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-slate-200 bg-white px-4 lg:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen((o) => !o)}
              className="rounded-md p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Toggle navigation menu"
              aria-expanded={mobileOpen}
            >
              <Menu className="h-5 w-5" />
            </button>
            <form onSubmit={handleSearch} className="relative hidden sm:block">
              <Search
                className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400"
                aria-hidden="true"
              />
              <label htmlFor="global-search" className="sr-only">
                {t("searchPlaceholder")}
              </label>
              <input
                id="global-search"
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={t("searchPlaceholder")}
                className="w-64 rounded-lg border border-slate-200 bg-slate-50 py-1.5 pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-emerald-600 focus:bg-white focus:outline-none lg:w-80"
              />
            </form>
          </div>

          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
              className="inline-flex items-center justify-center rounded-lg border border-slate-200 bg-white p-2 text-slate-700 hover:bg-slate-50"
            >
              {theme === "dark" ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4" />}
            </button>

            <button
              type="button"
              onClick={() => setLang(lang === "en" ? "hi" : "en")}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              aria-label="Switch language"
            >
              <Globe className="h-3.5 w-3.5 text-emerald-600" aria-hidden="true" />
              {lang === "en" ? "EN / हिं" : "हिं / EN"}
            </button>

            <div className="relative">
              <button
                type="button"
                onClick={() => setShowNotifs((s) => !s)}
                className="relative rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50"
                aria-label="Notification Center"
                aria-expanded={showNotifs}
                aria-haspopup="true"
              >
                <Bell className="h-4 w-4" />
                <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-emerald-600" />
              </button>
              {showNotifs && (
                <div className="absolute right-0 mt-2 w-72 rounded-xl border border-slate-200 bg-white p-3 shadow-lg">
                  <div className="text-xs font-semibold text-slate-900">
                    {bi("Portal Notifications", "पोर्टल सूचनाएं")}
                  </div>
                  <p className="mt-1 text-xs text-slate-600">
                    {bi("Signed in as", "वर्तमान भूमिका:")} <strong>{roleLabel}</strong>
                    {user?.department ? ` (${user.department})` : ""}.
                  </p>
                </div>
              )}
            </div>

            <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5">
              <User className="h-4 w-4 text-emerald-700" aria-hidden="true" />
              <div className="text-left">
                <div className="text-xs font-semibold text-slate-900">
                  {user?.full_name ?? "Guest"}
                </div>
                <div className="text-[10px] text-slate-500">{role}</div>
              </div>
            </div>
          </div>
        </header>

        <main id="main-content" className="flex-1 p-4 lg:p-6" tabIndex={-1}>
          <Outlet />
        </main>
      </div>
    </div>
  );
};
