import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BarChart3,
  ChevronLeft,
  ChevronRight,
  FolderKanban,
  Globe,
  LogIn,
  MapPin,
  Moon,
  Pause,
  Play,
  ShieldCheck,
  Sun,
} from "lucide-react";
import { api } from "../lib/api";
import { getPortalHome, useAuth } from "../context/AuthContext";
import { useLang } from "../context/LangContext";
import { useTheme } from "../context/ThemeContext";
import { NidaanLogo } from "../components/NidaanLogo";
import { HOME_COPY } from "../data/homeCopy";

const CAPABILITY_ICONS = [FolderKanban, Activity, ShieldCheck, AlertTriangle, MapPin, BarChart3];

export const HomePage: React.FC = () => {
  const { user } = useAuth();
  const { lang, setLang } = useLang();
  const { theme, toggleTheme } = useTheme();
  const c = HOME_COPY[lang];

  const [slideIdx, setSlideIdx] = useState(0);
  const [carouselPaused, setCarouselPaused] = useState<boolean>(() => {
    if (typeof window !== "undefined" && typeof window.matchMedia === "function") {
      return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    }
    return false;
  });
  const [fbName, setFbName] = useState("");
  const [fbTopic, setFbTopic] = useState(c.fbTopics[0]);
  const [fbMessage, setFbMessage] = useState("");
  const [fbStatus, setFbStatus] = useState<string | null>(null);
  const [fbIsError, setFbIsError] = useState(false);
  const [fbSubmitting, setFbSubmitting] = useState(false);
  const [kpis, setKpis] = useState<{
    total_complaints: number;
    active_issue_cases: number;
  } | null>(null);

  useEffect(() => {
    setFbTopic(c.fbTopics[0]);
  }, [lang]);

  useEffect(() => {
    if (carouselPaused) return undefined;
    const timer = window.setInterval(() => {
      setSlideIdx((i) => (i + 1) % c.slides.length);
    }, 6000);
    return () => window.clearInterval(timer);
  }, [carouselPaused, c.slides.length]);

  useEffect(() => {
    api
      .get<{ kpis: { total_complaints: number; active_issue_cases: number } }>("/dashboard/overview")
      .then((res) => setKpis(res.data.kpis))
      .catch(() => {});
  }, []);

  const currentSlide = c.slides[slideIdx];

  const handleFeedbackSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (fbMessage.trim().length < 5) {
      setFbIsError(true);
      setFbStatus(c.fbMinErr);
      return;
    }
    setFbSubmitting(true);
    setFbStatus(null);
    setFbIsError(false);
    try {
      const res = await api.post<{ message: string }>("/public/feedback", {
        name: fbName.trim() || "Visitor",
        topic: fbTopic,
        message: fbMessage.trim(),
      });
      setFbIsError(false);
      setFbStatus(res.data.message);
      setFbName("");
      setFbMessage("");
    } catch {
      setFbIsError(true);
      setFbStatus(c.fbNetErr);
    } finally {
      setFbSubmitting(false);
    }
  };

  return (
    <div className="relative min-h-screen bg-[#F8FAFC] text-slate-900">
      <img
        src="/images/portal-bg.jpg"
        alt=""
        aria-hidden="true"
        className="pointer-events-none fixed inset-0 z-0 h-full w-full object-cover opacity-85 dark:opacity-20 dark:invert"
      />
      <div className="relative z-10">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-50 focus:rounded-md focus:bg-[#0369A1] focus:px-3 focus:py-2 focus:text-sm focus:font-semibold focus:text-white"
      >
        {c.skipToContent}
      </a>
      {/* Topmost Utility Bar: NIDAAN far left, Hindi/English toggle far right */}
      <div className="bg-[#1B263B] text-slate-100">
        <div className="flex h-9 w-full items-center justify-between px-4 text-xs lg:px-8">
          <div className="flex items-center gap-2 text-left">
            <span
              className="inline-block h-2.5 w-4 shrink-0 rounded-xs bg-gradient-to-b from-orange-500 via-white to-green-600"
              aria-hidden="true"
            />
            <span className="font-medium">{c.topLeft}</span>
          </div>
          <div className="ml-auto flex items-center gap-2">
            <button
              type="button"
              onClick={() => setLang(lang === "en" ? "hi" : "en")}
              className="inline-flex items-center gap-1.5 rounded border border-slate-600 bg-slate-800 px-2.5 py-0.5 text-[11px] font-semibold text-amber-300 hover:bg-slate-700"
            >
              <Globe className="h-3 w-3" aria-hidden="true" />
              {c.langBtn}
            </button>
            <button
              type="button"
              onClick={toggleTheme}
              aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
              className="inline-flex items-center justify-center rounded border border-slate-600 bg-slate-800 p-1 text-slate-200 hover:bg-slate-700"
            >
              {theme === "dark" ? <Sun className="h-3.5 w-3.5 text-amber-300" /> : <Moon className="h-3.5 w-3.5" />}
            </button>
          </div>
        </div>
      </div>

      {/* Institutional Header */}
      <header className="border-b border-slate-200 bg-white">
        <div className="relative overflow-hidden">
          <img
            src="/images/portal-bg.jpg"
            alt=""
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 h-full w-full object-cover opacity-95 dark:opacity-25 dark:invert"
          />
          <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-white/25 via-transparent to-white/25 dark:from-slate-900/75 dark:via-slate-900/65 dark:to-slate-900/75" />
          <div className="relative z-10 flex w-full items-center justify-between gap-4 px-4 py-3.5 lg:px-8">
          <div className="flex items-center gap-4 text-left">
            <NidaanLogo size={72} dark={theme === "dark"} />
            <div>
              <div className="text-lg font-bold text-[#0369A1] dark:text-sky-400 sm:text-xl">
                {c.headerTitle}
              </div>
              <div className="text-sm font-medium text-slate-700">{c.headerSub}</div>
              <div className="text-xs text-slate-500">{c.headerModel}</div>
            </div>
          </div>

          <div className="ml-auto text-right">
            <div className="text-sm font-bold text-slate-800">{c.rightTitleHi}</div>
            <div className="text-xs font-semibold text-slate-600">{c.rightTitleEn}</div>
            <div className="text-[11px] text-slate-500">{c.rightProto}</div>
          </div>
          </div>
        </div>

        {/* Centered Dark Navy Navigation Bar */}
        <nav className="bg-[#243447] text-white" aria-label="Home Navigation">
          <div className="relative mx-auto flex max-w-6xl items-center justify-center px-4 py-2.5 lg:px-6">
            <ul className="flex flex-wrap items-center justify-center gap-2 text-xs font-semibold tracking-wide">
              <li>
                <Link to="/" className="rounded bg-slate-600/80 px-3.5 py-1.5 text-white">
                  {c.navHome}
                </Link>
              </li>
              <li>
                <a href="#guideline" className="rounded px-3.5 py-1.5 text-slate-200 hover:bg-slate-700">
                  {c.navGuideline}
                </a>
              </li>
              <li>
                <a href="#feedback" className="rounded px-3.5 py-1.5 text-slate-200 hover:bg-slate-700">
                  {c.navFeedback}
                </a>
              </li>
              <li>
                <a href="#about" className="rounded px-3.5 py-1.5 text-slate-200 hover:bg-slate-700">
                  {c.navAbout}
                </a>
              </li>
            </ul>

            <Link
              to={user ? getPortalHome(user.role) : "/login"}
              className="absolute right-4 inline-flex min-h-8 items-center gap-1.5 rounded bg-[#0369A1] px-3.5 py-1.5 text-xs font-bold text-white hover:bg-[#075985] lg:right-6"
            >
              <LogIn className="h-3.5 w-3.5" aria-hidden="true" />
              {user ? c.navPortal : c.navLogin}
            </Link>
          </div>
        </nav>
      </header>

      <main id="main-content" tabIndex={-1}>
      {/* Hero Section */}
      <section className="relative overflow-hidden border-b border-slate-200 bg-white/75 py-14 dark:bg-slate-900/75">
        <img
          src="/images/portal-bg.jpg"
          alt=""
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 h-full w-full object-cover opacity-95 dark:opacity-25 dark:invert"
        />
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-white/30 via-transparent to-transparent dark:from-slate-950/80 dark:via-slate-900/70 dark:to-slate-900/65" />

        <div className="relative z-10 mx-auto max-w-6xl px-4 lg:px-6">
          <h1 className="text-left text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl">
            <span className="text-[#0369A1]">{c.heroHighlight}</span> {c.heroRest}
          </h1>
          <div className="mt-3 h-1 w-20 rounded bg-[#0369A1]" />

          <div className="mt-8 grid grid-cols-1 items-center gap-10 lg:grid-cols-12">
            <div className="text-left lg:col-span-6">
              <p className="text-base leading-relaxed text-slate-800 sm:text-lg">{c.heroDesc}</p>

              <div className="mt-7 flex flex-wrap gap-3">
                <Link
                  to={user ? getPortalHome(user.role) : "/login"}
                  className="inline-flex min-h-10 items-center justify-center gap-2 rounded-lg bg-[#0369A1] px-6 py-3 text-sm font-bold text-white shadow-sm hover:bg-[#075985]"
                >
                  <LogIn className="h-4 w-4" aria-hidden="true" />
                  {user ? c.heroCtaPortal : c.heroCtaLogin}
                </Link>
              </div>

              <div className="mt-6 flex flex-wrap gap-6 text-sm font-bold text-slate-800">
                <Link
                  to={user ? getPortalHome(user.role) : "/login"}
                  className="inline-flex items-center gap-1.5 hover:text-[#0284C7]"
                >
                  {c.linkRootCause} <ArrowRight className="h-4 w-4" />
                </Link>
                <Link
                  to={user ? getPortalHome(user.role) : "/login"}
                  className="inline-flex items-center gap-1.5 hover:text-[#0284C7]"
                >
                  {c.linkIntegrity} <ArrowRight className="h-4 w-4" />
                </Link>
              </div>
            </div>

            <div className="lg:col-span-6">
              <div className="relative h-72 overflow-hidden rounded-xl border border-slate-300 bg-slate-900 shadow-lg sm:h-80">
                <img src={currentSlide.image} alt={currentSlide.alt} className="h-full w-full object-cover" />
                <div className="absolute inset-0 bg-gradient-to-t from-slate-950/90 via-slate-900/40 to-transparent" />

                <div className="absolute inset-x-0 bottom-0 p-5 text-white">
                  <div className="flex items-center justify-between gap-2">
                    <span className="rounded bg-[#0369A1] px-2.5 py-0.5 text-[11px] font-bold tracking-wider text-white">
                      {currentSlide.tag}
                    </span>
                    {kpis && (
                      <span className="text-xs font-semibold text-sky-200">
                        {kpis.total_complaints} {c.recordsLabel} · {kpis.active_issue_cases} {c.casesLabel}
                      </span>
                    )}
                  </div>
                  <h2 className="mt-2 text-lg font-bold text-white">{currentSlide.title}</h2>
                </div>

                <button
                  type="button"
                  onClick={() => setSlideIdx((i) => (i - 1 + c.slides.length) % c.slides.length)}
                  className="absolute left-3 top-1/2 inline-flex min-h-9 min-w-9 -translate-y-1/2 items-center justify-center rounded-full bg-slate-900/80 p-2 text-white hover:bg-slate-900"
                  aria-label="Previous slide"
                >
                  <ChevronLeft className="h-4 w-4" aria-hidden="true" />
                </button>
                <button
                  type="button"
                  onClick={() => setSlideIdx((i) => (i + 1) % c.slides.length)}
                  className="absolute right-3 top-1/2 inline-flex min-h-9 min-w-9 -translate-y-1/2 items-center justify-center rounded-full bg-slate-900/80 p-2 text-white hover:bg-slate-900"
                  aria-label="Next slide"
                >
                  <ChevronRight className="h-4 w-4" aria-hidden="true" />
                </button>

                <button
                  type="button"
                  onClick={() => setCarouselPaused((p) => !p)}
                  aria-pressed={carouselPaused}
                  aria-label={
                    carouselPaused
                      ? lang === "hi"
                        ? "स्लाइड शो चलाएं"
                        : "Play carousel slides"
                      : lang === "hi"
                      ? "स्लाइड शो रोकें"
                      : "Pause carousel slides"
                  }
                  className="absolute left-3 top-3 inline-flex min-h-8 min-w-8 items-center justify-center gap-1 rounded-full bg-slate-900/80 px-2.5 py-1 text-xs font-semibold text-white hover:bg-slate-900"
                >
                  {carouselPaused ? (
                    <Play className="h-3.5 w-3.5" aria-hidden="true" />
                  ) : (
                    <Pause className="h-3.5 w-3.5" aria-hidden="true" />
                  )}
                  <span>{carouselPaused ? (lang === "hi" ? "चलाएं" : "Play") : lang === "hi" ? "रोकें" : "Pause"}</span>
                </button>

                <div className="absolute bottom-2 right-4 flex items-center gap-1">
                  {c.slides.map((_, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => setSlideIdx(idx)}
                      aria-label={`Slide ${idx + 1}`}
                      aria-pressed={idx === slideIdx}
                      className="inline-flex min-h-6 min-w-6 items-center justify-center rounded-full p-1 hover:bg-white/15"
                    >
                      <span
                        aria-hidden="true"
                        className={`block h-2 rounded-full transition-all ${
                          idx === slideIdx ? "w-4 bg-sky-400" : "w-2 bg-white/75"
                        }`}
                      />
                    </button>
                  ))}
                </div>
              </div>
              <p className="mt-2.5 text-sm text-slate-700">{currentSlide.caption}</p>
            </div>
          </div>
        </div>
      </section>

      {/* Guidelines, Capabilities, About Us & Feedback */}
      <section id="guideline" className="mx-auto max-w-6xl px-4 py-12 lg:px-6">
        <h2 className="text-xl font-bold text-slate-900">{c.guidelineHeading}</h2>
        <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {c.guidelines.map((g) => (
            <div key={g.step} className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="text-sm font-bold text-[#0369A1]">{g.step}</div>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{g.desc}</p>
            </div>
          ))}
        </div>

        <h2 className="mt-12 text-xl font-bold text-slate-900">{c.capabilitiesHeading}</h2>
        <div className="mt-4 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {c.capabilities.map((cap, idx) => {
            const Icon = CAPABILITY_ICONS[idx % CAPABILITY_ICONS.length];
            return (
              <div key={cap.title} className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-sky-50 text-[#0369A1]">
                  <Icon className="h-5 w-5" aria-hidden="true" />
                </div>
                <h3 className="mt-3.5 text-base font-bold text-slate-900">{cap.title}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-slate-600">{cap.desc}</p>
              </div>
            );
          })}
        </div>

        {/* Expanded About Us Section */}
        <div id="about" className="mt-12 rounded-xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8">
          <h2 className="text-xl font-bold text-slate-900">{c.aboutHeading}</h2>
          <p className="mt-3 text-sm leading-relaxed text-slate-700 sm:text-base">{c.aboutP1}</p>
          <p className="mt-3 text-sm leading-relaxed text-slate-700 sm:text-base">{c.aboutP2}</p>
          <div className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-3">
            {c.aboutCards.map((ac) => (
              <div key={ac.title} className="rounded-lg border border-slate-200 bg-slate-50 p-4">
                <h3 className="text-sm font-bold text-[#0369A1]">{ac.title}</h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-600 sm:text-sm">{ac.desc}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Interactive Feedback Section */}
        <div id="feedback" className="mt-10 rounded-xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8">
          <h2 className="text-xl font-bold text-slate-900">{c.fbHeading}</h2>
          <p className="mt-1 text-sm text-slate-600">{c.fbSub}</p>
          <form onSubmit={(e) => void handleFeedbackSubmit(e)} className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="home-fb-name" className="block text-xs font-semibold text-slate-700">
                {c.fbNameLabel}
              </label>
              <input
                id="home-fb-name"
                type="text"
                value={fbName}
                onChange={(e) => setFbName(e.target.value)}
                placeholder={c.fbNamePlaceholder}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0284C7] focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="home-fb-topic" className="block text-xs font-semibold text-slate-700">
                {c.fbTopicLabel}
              </label>
              <select
                id="home-fb-topic"
                value={fbTopic}
                onChange={(e) => setFbTopic(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0284C7] focus:outline-none"
              >
                {c.fbTopics.map((tp) => (
                  <option key={tp} value={tp}>
                    {tp}
                  </option>
                ))}
              </select>
            </div>
            <div className="sm:col-span-2">
              <label htmlFor="home-fb-msg" className="block text-xs font-semibold text-slate-700">
                {c.fbMsgLabel}
              </label>
              <textarea
                id="home-fb-msg"
                rows={3}
                required
                minLength={5}
                aria-invalid={fbIsError}
                aria-describedby={fbStatus ? "home-fb-status" : undefined}
                value={fbMessage}
                onChange={(e) => setFbMessage(e.target.value)}
                placeholder={c.fbMsgPlaceholder}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0369A1] focus:outline-none"
              />
            </div>
            <div className="flex items-center gap-4 sm:col-span-2">
              <button
                type="submit"
                disabled={fbSubmitting}
                className="min-h-10 rounded-lg bg-[#0369A1] px-5 py-2.5 text-sm font-bold text-white hover:bg-[#075985] disabled:opacity-60"
              >
                {fbSubmitting ? c.fbSubmitting : c.fbSubmit}
              </button>
              {fbStatus && (
                <span
                  id="home-fb-status"
                  role={fbIsError ? "alert" : "status"}
                  className={`text-sm font-medium ${fbIsError ? "text-red-800" : "text-emerald-800"}`}
                >
                  {fbStatus}
                </span>
              )}
            </div>
          </form>
        </div>
      </section>
      </main>

      <footer className="border-t border-slate-200 bg-white py-5 text-center text-xs text-slate-600">
        {c.footer}
      </footer>
      </div>
    </div>
  );
};
