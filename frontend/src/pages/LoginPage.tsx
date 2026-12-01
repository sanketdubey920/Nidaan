import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Eye,
  EyeOff,
  Globe,
  KeyRound,
  Lock,
  LogIn,
  Mail,
  Moon,
  RefreshCw,
  ShieldCheck,
  Sun,
} from "lucide-react";
import { api } from "../lib/api";
import { getPortalHome, useAuth } from "../context/AuthContext";
import { useLang } from "../context/LangContext";
import { useTheme } from "../context/ThemeContext";
import { NidaanLogo } from "../components/NidaanLogo";

interface DemoProfile {
  num: string;
  title_en: string;
  title_hi: string;
  subtitle_en: string;
  subtitle_hi: string;
  username: string;
  pass: string;
}

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const { lang, setLang, bi } = useLang();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [captchaToken, setCaptchaToken] = useState("");
  const [captchaImg, setCaptchaImg] = useState("");
  const [altToken, setAltToken] = useState("");
  const [altQuestion, setAltQuestion] = useState("");
  const [altQuestionHi, setAltQuestionHi] = useState("");
  const [useAccessibleCaptcha, setUseAccessibleCaptcha] = useState(false);
  const [captchaAnswer, setCaptchaAnswer] = useState("");
  const [demoMode, setDemoMode] = useState(false);
  const [demoProfiles, setDemoProfiles] = useState<DemoProfile[]>([]);
  const [selectedProfile, setSelectedProfile] = useState<string | null>(null);
  const [showPass, setShowPass] = useState(false);
  const [remember, setRemember] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [forgotOpen, setForgotOpen] = useState(false);

  const loadCaptcha = async () => {
    try {
      const res = await api.get<{
        captcha_token: string;
        image_data_uri: string;
        alt_token?: string;
        alt_question?: string;
        alt_question_hi?: string;
      }>("/auth/captcha");
      setCaptchaToken(res.data.captcha_token);
      setCaptchaImg(res.data.image_data_uri);
      setAltToken(res.data.alt_token ?? "");
      setAltQuestion(res.data.alt_question ?? "");
      setAltQuestionHi(res.data.alt_question_hi ?? "");
      setCaptchaAnswer("");
    } catch {
      // ignore initial offline error
    }
  };

  useEffect(() => {
    void loadCaptcha();
    api
      .get<{ demo_mode?: boolean; profiles?: DemoProfile[] }>("/auth/demo-config")
      .then((res) => {
        if (res.data?.demo_mode) {
          setDemoMode(true);
          setDemoProfiles(Array.isArray(res.data.profiles) ? res.data.profiles : []);
        } else {
          setDemoMode(false);
          setDemoProfiles([]);
        }
      })
      .catch(() => {
        setDemoMode(false);
        setDemoProfiles([]);
      });
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (username.trim().length < 3 || password.length < 6) {
      setError(
        bi(
          "Please enter a valid username/email and password (min 6 characters).",
          "कृपया मान्य उपयोगकर्ता नाम/ईमेल और पासवर्ड (न्यूनतम 6 अक्षर) दर्ज करें।"
        )
      );
      return;
    }
    if (!captchaAnswer.trim()) {
      setError(bi("Please enter the security CAPTCHA code.", "कृपया सुरक्षा कैप्चा कोड दर्ज करें।"));
      return;
    }
    setLoading(true);
    try {
      const activeToken =
        useAccessibleCaptcha && altToken ? altToken : captchaToken;
      const authedUser = await login(
        username.trim(),
        password,
        remember,
        activeToken,
        captchaAnswer.trim()
      );
      navigate(getPortalHome(authedUser.role), { replace: true });
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        bi("Invalid credentials or server unreachable.", "अमान्य क्रेडेंशियल या सर्वर अनुपलब्ध।");
      setError(msg);
      void loadCaptcha();
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative flex min-h-screen flex-col justify-between overflow-hidden bg-[#F8FAFC] text-slate-900">
      <img
        src="/images/portal-bg.jpg"
        alt=""
        aria-hidden="true"
        className="pointer-events-none fixed inset-0 h-full w-full object-cover opacity-95 dark:opacity-25 dark:invert"
      />
      <div className="pointer-events-none fixed inset-0 bg-gradient-to-b from-white/20 via-transparent to-[#F8FAFC]/30 dark:from-slate-950/80 dark:via-slate-900/75 dark:to-slate-950/85" />

      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-50 focus:rounded-md focus:bg-[#0284C7] focus:px-3 focus:py-2 focus:text-sm focus:font-semibold focus:text-white"
      >
        {bi("Skip to main content", "मुख्य सामग्री पर जाएं")}
      </a>

      <main id="main-content" tabIndex={-1} className="relative z-10 mx-auto flex w-full max-w-xl flex-1 flex-col items-center justify-center px-4 py-10">
        <div className="mb-3 flex w-full items-center justify-end gap-2">
          <button
            type="button"
            aria-label="Switch language"
            onClick={() => setLang(lang === "en" ? "hi" : "en")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 shadow-xs hover:bg-slate-50"
          >
            <Globe className="h-3.5 w-3.5 text-[#0284C7]" aria-hidden="true" />
            {lang === "en" ? "हिन्दी / EN" : "EN / हिन्दी"}
          </button>
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
            className="rounded-lg border border-slate-200 bg-white p-2 text-slate-700 shadow-xs hover:bg-slate-50"
          >
            {theme === "dark" ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4" />}
          </button>
        </div>

        <div className="relative mb-6 flex w-full flex-col items-center overflow-hidden rounded-xl border border-slate-200 bg-white px-5 py-4 text-center shadow-xs">
          <img
            src="/images/portal-bg.jpg"
            alt=""
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 h-full w-full object-cover opacity-95 dark:opacity-25 dark:invert"
          />
          <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-white/25 via-transparent to-white/25 dark:from-slate-900/75 dark:via-slate-900/65 dark:to-slate-900/75" />
          <div className="relative z-10 flex flex-col items-center">
            <NidaanLogo size={68} dark={theme === "dark"} />
          <p className="mt-2 text-xs font-medium text-slate-600">
            {bi("Grievance Root-Cause Intelligence Platform · निदान", "शिकायत मूल-कारण विश्लेषण मंच · निदान")}
          </p>
          <h1 className="mt-1 text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">
            {bi("NIDAAN Access Management Gateway", "निदान अभिगम प्रबंधन प्रवेश द्वार")}
          </h1>
          <p className="mt-1 text-xs text-slate-600">
            {demoMode
              ? bi(
                  "Authorised Sign-In for Administrators, Department Officials & Analysts (Synthetic Demo)",
                  "प्रशासकों, विभागीय अधिकारियों और विश्लेषकों के लिए अधिकृत लॉग इन (कृत्रिम डेमो)"
                )
              : bi(
                  "Authorised Sign-In for Administrators, Department Officials & Analysts",
                  "प्रशासकों, विभागीय अधिकारियों और विश्लेषकों के लिए अधिकृत लॉग इन"
                )}
          </p>
          </div>
        </div>

        {demoMode && demoProfiles.length > 0 && (
        <div className="mb-4 w-full rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="mb-3 flex items-center justify-between">
            <span className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-700">
              <KeyRound className="h-3.5 w-3.5 text-[#0284C7]" aria-hidden="true" />
              {bi("Select Role Profile to Auto-Fill Credentials", "क्रेडेंशियल स्वतः भरने हेतु भूमिका चुनें")}
            </span>
            <span className="text-[11px] text-slate-600">{bi("Click to Select", "चयन करें")}</span>
          </div>

          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
            {demoProfiles.map((p) => {
              const active = selectedProfile === p.username;
              return (
                <button
                  key={p.username}
                  type="button"
                  aria-pressed={active}
                  onClick={() => {
                    setUsername(p.username);
                    setPassword(p.pass);
                    setSelectedProfile(p.username);
                    setError(null);
                  }}
                  className={`rounded-lg border p-3 text-left transition-colors ${
                    active
                      ? "border-[#0284C7] bg-sky-50/70"
                      : "border-slate-200 bg-white hover:border-[#0284C7] hover:bg-slate-50"
                  }`}
                >
                  <div className="text-xs font-bold text-slate-900">
                    {p.num}. {bi(p.title_en, p.title_hi)}
                  </div>
                  <div className="mt-0.5 text-[11px] text-slate-600">{bi(p.subtitle_en, p.subtitle_hi)}</div>
                </button>
              );
            })}
          </div>
        </div>
        )}

        <div className="w-full rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4" noValidate>
            {error && (
              <div
                id="login-error"
                role="alert"
                className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs font-medium text-red-900"
              >
                {error}
              </div>
            )}

            <div>
              <label htmlFor="login-username" className="block text-xs font-semibold text-slate-700">
                {bi("Email or Username", "ईमेल या उपयोगकर्ता नाम")}
              </label>
              <div className="relative mt-1">
                <Mail className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-500" aria-hidden="true" />
                <input
                  id="login-username"
                  type="text"
                  required
                  aria-invalid={Boolean(error)}
                  aria-describedby={error ? "login-error" : undefined}
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder={bi("Select a role above or enter official email", "ऊपर भूमिका चुनें या आधिकारिक ईमेल लिखें")}
                  className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm text-slate-900 focus:border-[#0284C7] focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label htmlFor="login-password" className="block text-xs font-semibold text-slate-700">
                {bi("Gateway Password", "गेटवे पासवर्ड")}
              </label>
              <div className="relative mt-1">
                <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-500" aria-hidden="true" />
                <input
                  id="login-password"
                  type={showPass ? "text" : "password"}
                  required
                  aria-invalid={Boolean(error)}
                  aria-describedby={error ? "login-error" : undefined}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={bi("Enter gateway password", "गेटवे पासवर्ड दर्ज करें")}
                  className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-10 text-sm text-slate-900 focus:border-[#0284C7] focus:outline-none"
                />
                <button
                  type="button"
                  onClick={() => setShowPass((s) => !s)}
                  className="absolute right-1.5 top-1.5 inline-flex min-h-7 min-w-7 items-center justify-center rounded text-slate-600 hover:text-slate-900"
                  aria-label={showPass ? "Hide password" : "Show password"}
                  aria-pressed={showPass}
                >
                  {showPass ? <EyeOff className="h-4 w-4" aria-hidden="true" /> : <Eye className="h-4 w-4" aria-hidden="true" />}
                </button>
              </div>
            </div>

            <div>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <label htmlFor="login-captcha" className="block text-xs font-semibold text-slate-700">
                  {bi("Security Verification", "सुरक्षा सत्यापन")}
                </label>
                {altQuestion && (
                  <button
                    type="button"
                    onClick={() => {
                      setUseAccessibleCaptcha((v) => !v);
                      setCaptchaAnswer("");
                    }}
                    aria-pressed={useAccessibleCaptcha}
                    className="min-h-6 rounded px-2 py-0.5 text-xs font-semibold text-[#0369A1] underline hover:bg-sky-50"
                  >
                    {useAccessibleCaptcha
                      ? bi("Use visual CAPTCHA image", "चित्र कैप्चा का उपयोग करें")
                      : bi("Use accessible text question", "सुलभ पाठ प्रश्न का उपयोग करें")}
                  </button>
                )}
              </div>
              {useAccessibleCaptcha && altQuestion ? (
                <div className="mt-1.5 flex flex-wrap items-center gap-2.5">
                  <p
                    id="login-captcha-prompt"
                    className="rounded-lg border border-sky-200 bg-sky-50 px-3 py-2 text-xs font-semibold text-slate-900"
                  >
                    {lang === "hi" && altQuestionHi ? altQuestionHi : altQuestion}
                  </p>
                  <button
                    type="button"
                    onClick={() => void loadCaptcha()}
                    className="inline-flex min-h-9 items-center gap-1 rounded-lg border border-slate-300 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                    aria-label="Refresh security question"
                  >
                    <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" /> {bi("Refresh", "नया प्रश्न")}
                  </button>
                </div>
              ) : (
                <div className="mt-1 flex flex-wrap items-center gap-2.5">
                  {captchaImg && (
                    <img
                      src={captchaImg}
                      alt="Visual CAPTCHA security code challenge; switch to accessible text question if needed"
                      className="h-11 w-40 rounded-lg border border-slate-300 object-cover"
                    />
                  )}
                  <button
                    type="button"
                    onClick={() => void loadCaptcha()}
                    className="inline-flex min-h-9 items-center gap-1 rounded-lg border border-slate-300 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                    aria-label="Refresh CAPTCHA"
                  >
                    <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" /> {bi("Refresh", "नया कोड")}
                  </button>
                </div>
              )}
              <div className="relative mt-2">
                <ShieldCheck className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-500" aria-hidden="true" />
                <input
                  id="login-captcha"
                  type="text"
                  required
                  maxLength={10}
                  aria-describedby={useAccessibleCaptcha ? "login-captcha-prompt" : undefined}
                  value={captchaAnswer}
                  onChange={(e) => setCaptchaAnswer(e.target.value)}
                  placeholder={useAccessibleCaptcha ? bi("Enter numeric answer", "उत्तर लिखें") : bi("Enter CAPTCHA code", "कोड लिखें")}
                  className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm uppercase text-slate-900 focus:border-[#0284C7] focus:outline-none"
                />
              </div>
            </div>

            <div className="flex items-center justify-between text-xs">
              <label className="flex items-center gap-2 text-slate-600">
                <input
                  type="checkbox"
                  checked={remember}
                  onChange={(e) => setRemember(e.target.checked)}
                  className="rounded border-slate-300 text-[#0284C7] focus:ring-[#0284C7]"
                />
                {bi("Remember me", "मुझे याद रखें")}
              </label>
              <button
                type="button"
                aria-expanded={forgotOpen}
                onClick={() => setForgotOpen((f) => !f)}
                className="font-medium text-[#0369A1] hover:underline"
              >
                {bi("Forgot password?", "पासवर्ड भूल गए?")}
              </button>
            </div>

            {forgotOpen && (
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
                {bi(
                  "Contact your NIDAAN Platform Administrator to reset credentials securely.",
                  "पासवर्ड रीसेट के लिए अपने निदान प्लेटफॉर्म प्रशासक से संपर्क करें।"
                )}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="flex min-h-10 w-full items-center justify-center gap-2 rounded-lg bg-[#0369A1] px-4 py-2.5 text-sm font-bold text-white hover:bg-[#075985] disabled:opacity-60"
            >
              <LogIn className="h-4 w-4" aria-hidden="true" />
              {loading
                ? bi("Authenticating...", "सत्यापन हो रहा है...")
                : bi("Authenticate & Access Portal", "सत्यापित करें और पोर्टल खोलें")}
            </button>
          </form>

          <div className="mt-5 border-t border-slate-100 pt-4 text-center">
            <p className="text-[11px] font-bold text-slate-700">
              {bi("Synthetic Demo Gateway · Server-Enforced JWT & RBAC", "कृत्रिम डेमो गेटवे · सर्वर-सत्यापित JWT एवं RBAC")}
            </p>
            <p className="mt-0.5 text-[11px] text-slate-600">
              {bi(
                "5 failed attempts trigger progressive rate backoff protection.",
                "5 असफल प्रयासों के बाद क्रमिक दर सुरक्षा (बैकऑफ़) सक्रिय होती है।"
              )}
            </p>
            <Link to="/" className="mt-2 inline-block text-xs font-semibold text-[#0369A1] hover:underline">
              {bi("← Back to Home", "← मुख्य पृष्ठ पर वापस जाएं")}
            </Link>
          </div>
        </div>
      </main>

      <div className="relative z-10 grid h-1.5 w-full grid-cols-3">
        <div className="bg-orange-500" />
        <div className="bg-white" />
        <div className="bg-green-600" />
      </div>
    </div>
  );
};
