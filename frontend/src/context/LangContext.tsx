import React, { createContext, useContext, useEffect, useState } from "react";

export type LangCode = "en" | "hi";

const DICT: Record<LangCode, Record<string, string>> = {
  en: {
    demoBanner: "SYNTHETIC DEMO DATA — Not real CM Helpline 181 citizen records",
    searchPlaceholder: "Search complaints, cases, districts...",
    overview: "Overview",
    complaints: "Complaints",
    issueCases: "Issue Cases",
    rootCause: "Root Cause Analysis",
    repeatComplaints: "Repeat Complaints",
    closureIntegrity: "Closure Integrity",
    geographic: "Geographic Intelligence",
    earlyWarnings: "Early Warnings",
    interventions: "Intervention Tracker",
    impact: "Impact Verification",
    reports: "Reports & Briefs",
    auditLogs: "Audit Logs",
    settings: "Settings",
    logout: "Sign Out",
  },
  hi: {
    demoBanner: "कृत्रिम डेमो डेटा — वास्तविक सीएम हेल्पलाइन 181 नागरिक रिकॉर्ड नहीं",
    searchPlaceholder: "शिकायतें, प्रकरण, जिले खोजें...",
    overview: "अवलोकन",
    complaints: "शिकायतें",
    issueCases: "समस्या प्रकरण",
    rootCause: "मूल कारण विश्लेषण",
    repeatComplaints: "पुनरावृत्ति शिकायतें",
    closureIntegrity: "निराकरण गुणवत्ता",
    geographic: "भौगोलिक बुद्धिमत्ता",
    earlyWarnings: "प्रारंभिक चेतावनी",
    interventions: "हस्तक्षेप ट्रैकर",
    impact: "प्रभाव सत्यापन",
    reports: "रिपोर्ट एवं संक्षिप्त",
    auditLogs: "ऑडिट लॉग",
    settings: "सेटिंग्स",
    logout: "साइन आउट",
  },
};

interface LangContextValue {
  lang: LangCode;
  setLang: (l: LangCode) => void;
  t: (key: string) => string;
  bi: (en: string, hi: string) => string;
}

const LangContext = createContext<LangContextValue | undefined>(undefined);

export const LangProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [lang, setLangState] = useState<LangCode>(() => {
    const saved = localStorage.getItem("nidaan_lang");
    return saved === "hi" ? "hi" : "en";
  });
  const [announcement, setAnnouncement] = useState("");

  useEffect(() => {
    document.documentElement.lang = lang;
    localStorage.setItem("nidaan_lang", lang);
  }, [lang]);

  const setLang = (next: LangCode) => {
    setLangState(next);
    setAnnouncement(
      next === "hi"
        ? "भाषा हिन्दी में बदली गई — Language switched to Hindi"
        : "Language switched to English — भाषा अंग्रेज़ी में बदली गई"
    );
  };

  const t = (key: string) => DICT[lang][key] ?? key;
  const bi = (en: string, hi: string) => (lang === "hi" ? hi : en);

  return (
    <LangContext.Provider value={{ lang, setLang, t, bi }}>
      {children}
      <div className="sr-only" role="status" aria-live="polite" aria-atomic="true">
        {announcement}
      </div>
    </LangContext.Provider>
  );
};

export function useLang(): LangContextValue {
  const ctx = useContext(LangContext);
  if (!ctx) throw new Error("useLang must be used inside LangProvider");
  return ctx;
}
