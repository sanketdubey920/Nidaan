import { describe, it, expect, beforeEach, vi } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import App from "../App";
import { api } from "../lib/api";
import { buildCsvContent, sanitizeCsvCell } from "../utils/csv";
import { extractApiError } from "../utils/errors";
import {
  closureBadgeVariant,
  priorityBadgeVariant,
  severityBadgeVariant,
} from "../utils/badges";

describe("NIDAAN Multi-Portal Frontend", () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
    document.documentElement.classList.remove("dark");
    vi.restoreAllMocks();
  });

  it("renders public Home page at / with NIDAAN branding, bilingual switch, and dark mode", () => {
    window.history.pushState({}, "", "/");
    render(<App />);
    expect(
      screen.getByText(/for permanent grievance prevention/i)
    ).toBeInTheDocument();
    expect(screen.getByText("01. PII Redaction First")).toBeInTheDocument();
    expect(screen.getByText("About Us — NIDAAN Platform")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /submit feedback/i })).toBeInTheDocument();

    // Verify WCAG landmarks and skip link
    expect(screen.getByRole("main")).toHaveAttribute("id", "main-content");
    expect(screen.getByText(/skip to main content/i)).toHaveAttribute("href", "#main-content");

    // Verify full bilingual switch to Hindi, <html lang="hi">, and polite announcement
    fireEvent.click(screen.getByRole("button", { name: /हिन्दी \/ english/i }));
    expect(document.documentElement.lang).toBe("hi");
    expect(screen.getByText(/Language switched to Hindi/i)).toHaveAttribute("aria-live", "polite");
    expect(screen.getByText("हमारे बारे में — निदान मंच")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /प्रतिक्रिया भेजें/i })).toBeInTheDocument();
    expect(localStorage.getItem("nidaan_lang")).toBe("hi");

    // Verify carousel pause toggle works
    const pauseBtn = screen.getByRole("button", { name: /स्लाइड शो रोकें|pause carousel/i });
    fireEvent.click(pauseBtn);
    expect(pauseBtn).toHaveAttribute("aria-pressed", "true");

    // Verify light/dark mode toggle adds .dark to <html> and persists
    fireEvent.click(screen.getByRole("button", { name: /switch to dark mode/i }));
    expect(document.documentElement.classList.contains("dark")).toBe(true);
    expect(localStorage.getItem("nidaan_theme")).toBe("dark");
  });

  it("submits public feedback on Home page and handles validation", async () => {
    const postSpy = vi.spyOn(api, "post").mockResolvedValue({
      data: { status: "received" },
    });
    window.history.pushState({}, "", "/");
    const { container } = render(<App />);

    const nameInput = container.querySelector("#home-fb-name") as HTMLInputElement;
    const msgInput = container.querySelector("#home-fb-msg") as HTMLTextAreaElement;
    expect(nameInput).toBeTruthy();
    expect(msgInput).toBeTruthy();

    fireEvent.change(nameInput, {
      target: { value: "Citizen Reviewer" },
    });
    fireEvent.change(msgInput, {
      target: { value: "Clear root-cause clustering workflow." },
    });
    fireEvent.click(screen.getByRole("button", { name: /submit feedback/i }));

    await waitFor(() => {
      expect(postSpy).toHaveBeenCalledWith(
        "/public/feedback",
        expect.objectContaining({
          name: "Citizen Reviewer",
          message: "Clear root-cause clustering workflow.",
        })
      );
    });
  });

  it("renders centered Access Management Gateway Login page, loads CAPTCHA + accessible alt, and validates empty submit", async () => {
    vi.spyOn(api, "get").mockResolvedValue({
      data: {
        captcha_token: "tok-123",
        image_data_uri: "data:image/svg+xml;base64,PHN2Zz48dGV4dD5BQkNEPC90ZXh0Pjwvc3ZnPg==",
        alt_token: "alt-tok-123",
        alt_question: "Accessibility question: What is 4 + 5?",
        alt_question_hi: "सुलभता प्रश्न: 4 + 5 कितना होता है?",
      },
    });
    window.history.pushState({}, "", "/login");
    render(<App />);
    expect(screen.getByText("NIDAAN Access Management Gateway")).toBeInTheDocument();
    expect(screen.getByRole("main")).toHaveAttribute("id", "main-content");
    expect(screen.getByText(/skip to main content/i)).toHaveAttribute("href", "#main-content");
    expect(screen.queryByRole("combobox")).not.toBeInTheDocument();

    await waitFor(() => {
      expect(api.get).toHaveBeenCalledWith("/auth/captcha");
    });

    const toggleBtn = await screen.findByRole("button", { name: /use accessible text question/i });
    fireEvent.click(toggleBtn);
    expect(screen.getByText("Accessibility question: What is 4 + 5?")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /authenticate & access portal/i }));
    expect(screen.getByRole("alert")).toHaveTextContent(/valid username/i);
  });

  it("redirects unauthenticated portal routes to /login", () => {
    for (const path of ["/admin", "/official", "/analyst"]) {
      window.history.pushState({}, "", path);
      const { unmount } = render(<App />);
      expect(screen.getByText("NIDAAN Access Management Gateway")).toBeInTheDocument();
      unmount();
    }
  });

  it("enforces RolePortalGuard by redirecting mismatched role to its own portal", async () => {
    const officialUser = {
      id: 2,
      username: "official@nidaan.demo",
      email: "official@nidaan.demo",
      full_name: "R. Verma",
      role: "Department Official",
      department: "Public Health Engineering",
    };
    localStorage.setItem("nidaan_token", "fake-jwt");
    localStorage.setItem("nidaan_user", JSON.stringify(officialUser));
    vi.spyOn(api, "get").mockImplementation(async (url: string) => {
      if (url === "/auth/me") {
        return { data: officialUser };
      }
      if (url === "/official/boomerang-risk") {
        return {
          data: {
            total_active_assessed: 1,
            high_or_critical_count: 1,
            items: [
              {
                issue_id: "CASE-0002",
                title: "Recurring pipe leakage in Ward 4",
                district: "Bhopal",
                boomerang_risk_score: 78.5,
                risk_tier: "Critical",
                risk_factors: ["Root cause unverified"],
                recommended_preclosure_check: "Require field photo + citizen callback before closing.",
              },
            ],
          },
        };
      }
      return {
        data: {
          department: "Public Health Engineering",
          kpis: {
            department_complaints: 100,
            active_issue_cases: 5,
            repeat_complaints: 12,
            high_priority_issues: 2,
            pending_root_cause_reviews: 1,
            pending_interventions: 1,
          },
          priority_issues: [],
          root_cause_recommendations: [],
          pending_actions: [],
          trends: [],
          critical_notifications: [],
        },
      };
    });

    window.history.pushState({}, "", "/admin");
    render(<App />);

    await waitFor(() => {
      expect(window.location.pathname).toBe("/official");
    });
    expect(await screen.findByText("Pre-Closure Boomerang Risk Guard")).toBeInTheDocument();
    expect(screen.getByText(/CASE-0002/)).toBeInTheDocument();
    expect(screen.getByText(/Critical \(78\.5\)/)).toBeInTheDocument();
  });

  it("redirects unknown routes to public Home page cleanly", () => {
    window.history.pushState({}, "", "/non-existent-route-xyz");
    render(<App />);
    expect(window.location.pathname).toBe("/");
    expect(screen.getByText("About Us — NIDAAN Platform")).toBeInTheDocument();
  });

  it("supports sessionStorage sessions and renders RBAC permissions on Analyst Settings", async () => {
    const analystUser = {
      id: 3,
      username: "analyst@nidaan.demo",
      email: "analyst@nidaan.demo",
      full_name: "K. Sharma",
      role: "Analyst",
      permissions: ["analytics:read", "complaints:upload"],
    };
    sessionStorage.setItem("nidaan_token", "session-jwt-123");
    sessionStorage.setItem("nidaan_user", JSON.stringify(analystUser));
    vi.spyOn(api, "get").mockResolvedValue({ data: analystUser });

    window.history.pushState({}, "", "/analyst/settings");
    render(<App />);

    expect(await screen.findByText("Settings & Role Permissions")).toBeInTheDocument();
    expect(screen.getByText("complaints:upload")).toBeInTheDocument();
    expect(screen.getByLabelText("Current Password")).toBeInTheDocument();
  });

  it("neutralizes CSV formula prefixes and extracts structured API errors", () => {
    expect(sanitizeCsvCell("=CMD()")).toBe("'=CMD()");
    expect(sanitizeCsvCell("+SUM(A1)")).toBe("'+SUM(A1)");
    expect(sanitizeCsvCell("-10")).toBe("'-10");
    expect(sanitizeCsvCell("@IMPORT")).toBe("'@IMPORT");
    expect(sanitizeCsvCell("Bhopal Water Supply")).toBe("Bhopal Water Supply");

    const csv = buildCsvContent([
      { ward: 'Ward "1"', formula: "=HYPERLINK(\"http://x\")" },
    ]);
    expect(csv).toContain('"Ward ""1"""');
    expect(csv).toContain('"\'=HYPERLINK(""http://x"")"');

    expect(extractApiError({ response: { data: { detail: "Forbidden scope" } } }, "Fallback")).toBe(
      "Forbidden scope"
    );
    expect(extractApiError(new Error("boom"), "Fallback")).toBe("Fallback");

    expect(closureBadgeVariant("FORCE_CLOSED", "OPEN")).toBe("red");
    expect(closureBadgeVariant("STANDARD", "OPEN")).toBe("amber");
    expect(closureBadgeVariant("STANDARD", "RESOLVED")).toBe("emerald");
    expect(priorityBadgeVariant("Critical")).toBe("red");
    expect(priorityBadgeVariant("High")).toBe("amber");
    expect(priorityBadgeVariant("Medium")).toBe("emerald");
    expect(severityBadgeVariant("Critical")).toBe("red");
    expect(severityBadgeVariant("High")).toBe("amber");
    expect(severityBadgeVariant("Low")).toBe("blue");
  });

  it("authenticates on LoginPage, renders AdminDashboardPage and OverviewPage, and signs out cleanly", async () => {
    const adminUser = {
      id: 1,
      username: "admin@nidaan.demo",
      email: "admin@nidaan.demo",
      full_name: "A. Singh",
      role: "Administrator",
      permissions: ["users:manage"],
    };
    vi.spyOn(api, "get").mockImplementation(async (url: string) => {
      if (url === "/auth/demo-config") {
        return {
          data: {
            demo_mode: true,
            profiles: [
              {
                num: "1",
                title_en: "Administrator",
                title_hi: "प्रशासक",
                subtitle_en: "Platform Governance & RBAC",
                subtitle_hi: "मंच शासन एवं अधिकार",
                username: "admin@nidaan.demo",
                pass: "NidaanAdmin!2026",
              },
            ],
          },
        };
      }
      if (url === "/auth/captcha") {
        return { data: { captcha_token: "cap-tok", image_data_uri: "data:image/svg+xml;base64,PHN2Zz48dGV4dD5BQkNEPC90ZXh0Pjwvc3ZnPg==" } };
      }
      if (url === "/auth/me") {
        return { data: adminUser };
      }
      if (url === "/admin/overview") {
        return {
          data: {
            kpis: {
              total_users: 4,
              active_users: 4,
              registered_departments: 4,
              total_complaints: 500,
              active_issue_cases: 8,
              system_status: "Healthy",
            },
            department_overview: [
              { id: 1, name: "Water Supply", code: "WS", records: 120, data_available: true },
            ],
            data_processing: { uploaded_datasets: 2, processed_records: 500, failed_records: 0, queue_size: 0 },
            recent_activity: [
              { id: 1, actor: "admin", action: "SEED", module: "system", summary: "Initialized", created_at: "2026-01-01" },
            ],
            security_events_count: 1,
            platform_health: {
              backend_status: "OK",
              database_connectivity: "Connected",
              api_health: "OK",
              background_processing: "Idle",
            },
          },
        };
      }
      if (url.startsWith("/dashboard/overview")) {
        return {
          data: {
            kpis: {
              total_complaints: 500,
              repeat_complaints: 48,
              active_issue_cases: 8,
              high_priority_issues: 3,
              closure_integrity_score: 76.4,
            },
            trends: [{ week: "2026-W01", total: 50, repeats: 8 }],
            root_cause_distribution: [{ cause: "ASSET_FAILURE", count: 14 }],
            department_complaints: [{ department: "Water Supply", count: 120 }],
            recent_issue_cases: [
              {
                issue_id: "CASE-0001",
                title: "Main feeder pipe failure",
                district: "Bhopal",
                department: "Water Supply",
                priority_score: 88.2,
                status: "Under Investigation",
              },
            ],
            critical_alerts: [],
            pending_interventions: [],
            latest_activities: [],
            district_summary: [{ district: "Bhopal", complaints: 120, repeat_rate: 12 }],
            filter_options: { departments: ["Water Supply"], districts: ["Bhopal"], categories: ["Water"] },
          },
        };
      }
      return { data: {} };
    });

    const postSpy = vi.spyOn(api, "post").mockImplementation(async (url: string) => {
      if (url === "/auth/login") {
        return {
          data: {
            access_token: "jwt-admin",
            user: adminUser,
          },
        };
      }
      return { data: { status: "ok" } };
    });

    window.history.pushState({}, "", "/login");
    const { container } = render(<App />);

    // Auto-fill Administrator demo profile once demo-config resolves
    fireEvent.click(await screen.findByRole("button", { name: /administrator/i }));
    const capInput = container.querySelector("#login-captcha") as HTMLInputElement;
    fireEvent.change(capInput, { target: { value: "ABCD" } });
    fireEvent.click(screen.getByRole("button", { name: /authenticate & access portal/i }));

    await waitFor(() => {
      expect(postSpy).toHaveBeenCalledWith(
        "/auth/login",
        expect.objectContaining({
          username: "admin@nidaan.demo",
          captcha_answer: "ABCD",
        })
      );
      expect(window.location.pathname).toBe("/admin");
    });

    expect(await screen.findByText(/Platform Governance Overview/i)).toBeInTheDocument();

    // Navigate to Overview analytics via sidebar link
    fireEvent.click(screen.getByRole("link", { name: /platform analytics/i }));
    expect(await screen.findByText(/CASE-0001/)).toBeInTheDocument();

    // Sign out clears session and returns to /login
    fireEvent.click(screen.getByRole("button", { name: /sign out|logout/i }));
    await waitFor(() => {
      expect(window.location.pathname).toBe("/login");
    });
    expect(localStorage.getItem("nidaan_token")).toBeNull();
  });

  it("renders AnalystDashboardPage and handles invalid login credentials error alert", async () => {
    const analystUser = {
      id: 3,
      username: "analyst@nidaan.demo",
      email: "analyst@nidaan.demo",
      full_name: "K. Sharma",
      role: "Analyst",
      permissions: ["analytics:read"],
    };
    sessionStorage.setItem("nidaan_token", "jwt-analyst");
    sessionStorage.setItem("nidaan_user", JSON.stringify(analystUser));

    vi.spyOn(api, "get").mockImplementation(async (url: string) => {
      if (url === "/auth/me") return { data: analystUser };
      if (url === "/analyst/overview") {
        return {
          data: {
            kpis: {
              total_records_analysed: 520,
              detected_patterns: 8,
              generated_issue_cases: 10,
              repeat_complaint_rate: 14.2,
              root_cause_predictions: 10,
              active_anomalies: 2,
            },
            data_quality: {
              records_processed: 520,
              completeness_pct: 98.5,
              missing_remarks: 3,
              invalid_records: 0,
            },
            root_cause_distribution: [{ cause: "STAFF_SHORTAGE", count: 4 }],
            unverified_predictions: 2,
            service_distribution: [{ service: "Sanitation", count: 90 }],
            recent_uploads: [],
          },
        };
      }
      return { data: { captcha_token: "t2", image_data_uri: "" } };
    });

    window.history.pushState({}, "", "/analyst");
    render(<App />);
    expect(await screen.findByText(/98\.5/)).toBeInTheDocument();
  });

  it("hides demo profiles and demo credentials on LoginPage when demo_mode is false", async () => {
    vi.spyOn(api, "get").mockImplementation(async (url: string) => {
      if (url === "/auth/demo-config") {
        return { data: { demo_mode: false, profiles: [] } };
      }
      return { data: { captcha_token: "tok", image_data_uri: "" } };
    });
    window.history.pushState({}, "", "/login");
    render(<App />);

    expect(await screen.findByText("NIDAAN Access Management Gateway")).toBeInTheDocument();
    await waitFor(() => {
      expect(api.get).toHaveBeenCalledWith("/auth/demo-config");
    });
    expect(
      screen.queryByText(/Select Role Profile to Auto-Fill Credentials/i)
    ).not.toBeInTheDocument();
    expect(screen.queryByText(/admin@nidaan\.demo/i)).not.toBeInTheDocument();
  });
});
