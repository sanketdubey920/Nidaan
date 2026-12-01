import { describe, it, expect, beforeEach, vi } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import App from "../App";
import { api } from "../lib/api";
import { buildCsvContent, sanitizeCsvCell } from "../utils/csv";
import { extractApiError } from "../utils/errors";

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

    // Verify full bilingual switch to Hindi and persistence
    fireEvent.click(screen.getByRole("button", { name: /हिन्दी \/ english/i }));
    expect(screen.getByText("हमारे बारे में — निदान मंच")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /प्रतिक्रिया भेजें/i })).toBeInTheDocument();
    expect(localStorage.getItem("nidaan_lang")).toBe("hi");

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

  it("renders centered Access Management Gateway Login page, loads CAPTCHA, and validates empty submit", async () => {
    vi.spyOn(api, "get").mockResolvedValue({
      data: {
        captcha_token: "tok-123",
        svg: "<svg><text>12+3</text></svg>",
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
  });
});
