import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, getPortalHome, useAuth, type UserRole } from "./context/AuthContext";
import { LangProvider } from "./context/LangContext";
import { ThemeProvider } from "./context/ThemeContext";
import { Layout } from "./components/Layout";
import { HomePage } from "./pages/HomePage";
import { LoginPage } from "./pages/LoginPage";
import { OverviewPage } from "./pages/OverviewPage";
import { ComplaintsPage } from "./pages/ComplaintsPage";
import { IssueCasesPage } from "./pages/IssueCasesPage";
import { IssueCaseDetailPage } from "./pages/IssueCaseDetailPage";
import { RootCausePage } from "./pages/RootCausePage";
import { RepeatComplaintsPage } from "./pages/RepeatComplaintsPage";
import { ClosureIntegrityPage } from "./pages/ClosureIntegrityPage";
import { GeographicPage } from "./pages/GeographicPage";
import { EarlyWarningsPage } from "./pages/EarlyWarningsPage";
import { InterventionsPage } from "./pages/InterventionsPage";
import { ImpactPage } from "./pages/ImpactPage";
import { ReportsPage } from "./pages/ReportsPage";
import { AuditLogsPage } from "./pages/AuditLogsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { AdminDashboardPage } from "./pages/admin/AdminDashboardPage";
import { AdminUsersPage } from "./pages/admin/AdminUsersPage";
import { AdminDepartmentsPage } from "./pages/admin/AdminDepartmentsPage";
import { AdminRolesPage } from "./pages/admin/AdminRolesPage";
import { AdminDatasetsPage } from "./pages/admin/AdminDatasetsPage";
import { AdminMonitoringPage } from "./pages/admin/AdminMonitoringPage";
import { OfficialDashboardPage } from "./pages/official/OfficialDashboardPage";
import { AnalystDashboardPage } from "./pages/analyst/AnalystDashboardPage";
import { AnalystDataQualityPage } from "./pages/analyst/AnalystDataQualityPage";

const RolePortalGuard: React.FC<{
  allowedRole: UserRole;
  children: React.ReactNode;
}> = ({ allowedRole, children }) => {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-600">
        Loading NIDAAN portal...
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  if (user.role !== allowedRole) {
    return <Navigate to={getPortalHome(user.role)} replace />;
  }
  return <>{children}</>;
};

export function App() {
  return (
    <ThemeProvider>
      <LangProvider>
        <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/login" element={<LoginPage />} />

            {/* 1. ADMINISTRATOR PORTAL */}
            <Route
              path="/admin"
              element={
                <RolePortalGuard allowedRole="Administrator">
                  <Layout />
                </RolePortalGuard>
              }
            >
              <Route index element={<AdminDashboardPage />} />
              <Route path="users" element={<AdminUsersPage />} />
              <Route path="departments" element={<AdminDepartmentsPage />} />
              <Route path="roles" element={<AdminRolesPage />} />
              <Route path="datasets" element={<AdminDatasetsPage />} />
              <Route path="analytics" element={<OverviewPage />} />
              <Route path="monitoring" element={<AdminMonitoringPage />} />
              <Route path="audit-logs" element={<AuditLogsPage />} />
              <Route path="notifications" element={<EarlyWarningsPage />} />
              <Route path="settings" element={<SettingsPage />} />
            </Route>

            {/* 2. DEPARTMENT OFFICIAL PORTAL */}
            <Route
              path="/official"
              element={
                <RolePortalGuard allowedRole="Department Official">
                  <Layout />
                </RolePortalGuard>
              }
            >
              <Route index element={<OfficialDashboardPage />} />
              <Route path="complaints" element={<ComplaintsPage />} />
              <Route path="issue-cases" element={<IssueCasesPage />} />
              <Route path="issue-cases/:issueId" element={<IssueCaseDetailPage />} />
              <Route path="root-cause" element={<RootCausePage />} />
              <Route path="repeat-complaints" element={<RepeatComplaintsPage />} />
              <Route path="closure-integrity" element={<ClosureIntegrityPage />} />
              <Route path="geographic" element={<GeographicPage />} />
              <Route path="early-warnings" element={<EarlyWarningsPage />} />
              <Route path="interventions" element={<InterventionsPage />} />
              <Route path="impact" element={<ImpactPage />} />
              <Route path="reports" element={<ReportsPage />} />
              <Route path="notifications" element={<EarlyWarningsPage />} />
              <Route path="settings" element={<SettingsPage />} />
            </Route>

            {/* 3. ANALYST PORTAL */}
            <Route
              path="/analyst"
              element={
                <RolePortalGuard allowedRole="Analyst">
                  <Layout />
                </RolePortalGuard>
              }
            >
              <Route index element={<AnalystDashboardPage />} />
              <Route path="upload" element={<ComplaintsPage />} />
              <Route path="data-quality" element={<AnalystDataQualityPage />} />
              <Route path="complaints" element={<OverviewPage />} />
              <Route path="patterns" element={<IssueCasesPage />} />
              <Route path="issue-cases" element={<IssueCasesPage />} />
              <Route path="issue-cases/:issueId" element={<IssueCaseDetailPage />} />
              <Route path="root-cause" element={<RootCausePage />} />
              <Route path="repeat-complaints" element={<RepeatComplaintsPage />} />
              <Route path="geographic" element={<GeographicPage />} />
              <Route path="early-warnings" element={<EarlyWarningsPage />} />
              <Route path="impact" element={<ImpactPage />} />
              <Route path="reports" element={<ReportsPage />} />
              <Route path="settings" element={<SettingsPage />} />
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </LangProvider>
    </ThemeProvider>
  );
}

export default App;
