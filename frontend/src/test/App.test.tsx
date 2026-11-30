import { describe, it, expect, beforeEach, vi } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import App from "../App";
import { api } from "../lib/api";

describe("NIDAAN Multi-Portal Frontend", () => {
  beforeEach(() => {
    localStorage.clear();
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
      return {
        data: {
          kpis: {},
          issue_cases: [],
          alerts: [],
          interventions: [],
        },
      };
    });

    window.history.pushState({}, "", "/admin");
    render(<App />);

    await waitFor(() => {
      expect(window.location.pathname).toBe("/official");
    });
  });
});
