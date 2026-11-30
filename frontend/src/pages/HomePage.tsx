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
  ShieldCheck,
  Sun,
} from "lucide-react";
import { api } from "../lib/api";
import { getPortalHome, useAuth } from "../context/AuthContext";
import { type LangCode, useLang } from "../context/LangContext";
import { useTheme } from "../context/ThemeContext";
import { NidaanLogo } from "../components/NidaanLogo";

const COPY: Record<
  LangCode,
  {
    topLeft: string;
    langBtn: string;
    headerTitle: string;
    headerSub: string;
    headerModel: string;
    rightTitleHi: string;
    rightTitleEn: string;
    rightProto: string;
    navHome: string;
    navGuideline: string;
    navFeedback: string;
    navAbout: string;
    navLogin: string;
    navPortal: string;
    heroHighlight: string;
    heroRest: string;
    heroDesc: string;
    heroCtaLogin: string;
    heroCtaPortal: string;
    linkRootCause: string;
    linkIntegrity: string;
    recordsLabel: string;
    casesLabel: string;
    guidelineHeading: string;
    capabilitiesHeading: string;
    aboutHeading: string;
    aboutP1: string;
    aboutP2: string;
    aboutCards: Array<{ title: string; desc: string }>;
    fbHeading: string;
    fbSub: string;
    fbNameLabel: string;
    fbNamePlaceholder: string;
    fbTopicLabel: string;
    fbTopics: string[];
    fbMsgLabel: string;
    fbMsgPlaceholder: string;
    fbSubmit: string;
    fbSubmitting: string;
    fbMinErr: string;
    fbNetErr: string;
    footer: string;
    guidelines: Array<{ step: string; desc: string }>;
    capabilities: Array<{ title: string; desc: string }>;
    slides: Array<{ image: string; alt: string; title: string; caption: string; tag: string }>;
  }
> = {
  en: {
    topLeft: "NIDAAN · Grievance Root-Cause Intelligence Layer (Synthetic Demo)",
    langBtn: "हिन्दी / English",
    headerTitle: "NIDAAN",
    headerSub: "Root-Cause Analytics & Repeat-Complaint Prevention",
    headerModel: "State Helpline Workflow Model (L1–L4)",
    rightTitleHi: "निदान — शिकायत मूल-कारण एवं पुनरावृत्ति रोकथाम",
    rightTitleEn: "NIDAAN Intelligence & Prevention Platform",
    rightProto: "Hackathon Prototype — Synthetic Demo Data | Not an Official Government Portal",
    navHome: "HOME",
    navGuideline: "GUIDELINE",
    navFeedback: "FEEDBACK",
    navAbout: "ABOUT US",
    navLogin: "LOG IN",
    navPortal: "PORTAL",
    heroHighlight: "Integrated Root-Cause Intelligence",
    heroRest: "for Permanent Grievance Prevention",
    heroDesc:
      "NIDAAN is an analytics layer designed to complement existing grievance redressal systems. Rather than merely classifying tickets faster, it analyses authorised de-identified records to detect recurring clusters, identify likely service-delivery root causes, assess closure integrity, recommend preventive interventions, and verify whether repeat complaints fell.",
    heroCtaLogin: "Official Login / Demo",
    heroCtaPortal: "Open My Role Portal",
    linkRootCause: "Explore Root Cause Analytics",
    linkIntegrity: "Closure Integrity Signals",
    recordsLabel: "Records",
    casesLabel: "Cases",
    guidelineHeading: "Operational & Governance Guidelines",
    capabilitiesHeading: "Platform Capabilities",
    aboutHeading: "About Us — NIDAAN Platform",
    aboutP1:
      "NIDAAN (Grievance Root-Cause Intelligence and Repeat-Complaint Prevention Platform) is built to help public service departments move from reactive ticket-closing to permanent problem prevention across L1–L4 helpline workflows.",
    aboutP2:
      "Instead of treating recurring citizen complaints as isolated tickets, NIDAAN connects Administrators, Department Officials, and Data Analysts in one governed workspace—combining multilingual Hindi/English/Hinglish normalisation, clustering, closure-integrity checks, and before/after impact verification.",
    aboutCards: [
      {
        title: "Three Role-Based Portals",
        desc: "Administrators govern users, departments, and system health; Department Officials investigate issues and approve interventions; Analysts prepare datasets and detect patterns.",
      },
      {
        title: "Privacy & Guardrails by Design",
        desc: "Personal identifiers (phones, 12-digit IDs, emails, addresses, names) are redacted before analytics. No individual officer rankings or automated adverse actions exist.",
      },
      {
        title: "Measurable Prevention Loop",
        desc: "Follows DETECT → DIAGNOSE → PRIORITISE → ACT → VERIFY with 8-week before/after Difference-in-Differences comparisons against matched control wards.",
      },
    ],
    fbHeading: "Submit Feedback",
    fbSub: "Share your observations or suggestions on NIDAAN's workflows, guidelines, or usability.",
    fbNameLabel: "Your Name (Optional)",
    fbNamePlaceholder: "e.g. A. Citizen",
    fbTopicLabel: "Topic",
    fbTopics: ["Platform Usability", "Guidelines & Governance", "Data & Analytics", "General"],
    fbMsgLabel: "Feedback Message",
    fbMsgPlaceholder: "Write your feedback here...",
    fbSubmit: "Submit Feedback",
    fbSubmitting: "Submitting...",
    fbMinErr: "Please enter at least 5 characters for your feedback.",
    fbNetErr: "Unable to submit feedback right now. Please try again.",
    footer: "NIDAAN — Grievance Root-Cause Intelligence & Repeat-Complaint Prevention Platform · Synthetic Demo Prototype",
    guidelines: [
      {
        step: "01. PII Redaction First",
        desc: "Phone numbers, 12-digit IDs, emails, addresses, and honorific+name patterns are automatically redacted before analytics or logging.",
      },
      {
        step: "02. Evidence Before Action",
        desc: "Issue Cases require at least 3 distinct complainants within 45 days; single repeat filers never inflate cluster counts.",
      },
      {
        step: "03. Human-in-the-Loop",
        desc: "System root-cause hypotheses must be reviewed and verified (Accept, Reject, or Modify) by authorised officials.",
      },
      {
        step: "04. Process-Level Integrity",
        desc: "Closure Integrity scores evaluate office/process workflows with k-anonymity (n ≥ 5) and never rank individual officers.",
      },
      {
        step: "05. Honest Impact Caveats",
        desc: "Before/after and DiD comparisons are explicitly labelled as indicative observed changes, not proven causal impact.",
      },
    ],
    capabilities: [
      {
        title: "Recurring Issue Cases",
        desc: "Detects near-duplicates across Hindi, English, and Hinglish while preventing repeat-filer inflation.",
      },
      {
        title: "Root Cause Intelligence",
        desc: "Maps clusters to Asset Failure, Capacity, Process, Staff, Information, or Policy gaps for official verification.",
      },
      {
        title: "Closure Integrity",
        desc: "Office and process-level signals (boomerangs, force-closures, template remarks) with k-anonymity (n ≥ 5).",
      },
      {
        title: "EWMA Early Warnings",
        desc: "Flags emerging ward/service bursts and multi-ward policy escalation candidates early.",
      },
      {
        title: "Geographic Intelligence",
        desc: "Interactive Madhya Pradesh synthetic district map paired with an accessible hotspot table.",
      },
      {
        title: "Impact Verification",
        desc: "Compares complaint trends before and after interventions against matched control wards.",
      },
    ],
    slides: [
      {
        image: "/images/civic-inspection.jpg",
        alt: "Municipal water works engineer and technicians inspecting a public supply pipeline",
        title: "Detect Recurring Patterns & Boomerangs",
        caption: "Field inspection & permanent root-repair tracking across synthetic wards (≥3 distinct complainants within 45 days).",
        tag: "DETECT & DIAGNOSE",
      },
      {
        image: "/images/hero-bg.jpg",
        alt: "State public administration building exterior",
        title: "Office-Level Closure Integrity Monitoring",
        caption: "Tracks boomerang rate, force-closures, template remarks, and remark mismatches with k-anonymity (n ≥ 5).",
        tag: "CLOSURE INTEGRITY",
      },
      {
        image: "/images/civic-inspection.jpg",
        alt: "Preventive infrastructure maintenance verification",
        title: "Preventive Intervention Impact (8w / 8w DiD)",
        caption: "Measures before/after complaint volume changes against matched control wards, labelled as indicative observed change.",
        tag: "ACT & VERIFY",
      },
    ],
  },
  hi: {
    topLeft: "निदान · शिकायत मूल-कारण विश्लेषण मंच (कृत्रिम डेमो)",
    langBtn: "English / हिन्दी",
    headerTitle: "निदान (NIDAAN)",
    headerSub: "मूल-कारण विश्लेषण एवं पुनरावृत्ति रोकथाम",
    headerModel: "राज्य हेल्पलाइन कार्यप्रवाह मॉडल (L1–L4)",
    rightTitleHi: "निदान — शिकायत मूल-कारण एवं पुनरावृत्ति रोकथाम",
    rightTitleEn: "निदान बुद्धिमत्ता एवं निवारण मंच",
    rightProto: "हैकथॉन प्रोटोटाइप — कृत्रिम डेमो डेटा | आधिकारिक सरकारी पोर्टल नहीं",
    navHome: "मुख्य पृष्ठ",
    navGuideline: "दिशानिर्देश",
    navFeedback: "प्रतिक्रिया",
    navAbout: "हमारे बारे में",
    navLogin: "लॉग इन",
    navPortal: "पोर्टल",
    heroHighlight: "स्थायी शिकायत निवारण के लिए",
    heroRest: "एकीकृत मूल-कारण विश्लेषण",
    heroDesc:
      "निदान एक विश्लेषण परत है जिसे मौजूदा शिकायत निवारण प्रणालियों के पूरक के रूप में तैयार किया गया है। यह केवल टिकटों को तेज़ी से वर्गीकृत करने के बजाय, अनाम डेटा का विश्लेषण कर बार-बार आने वाले पैटर्न पहचानता है, संभावित मूल कारण बताता है, निराकरण गुणवत्ता जांचता है और स्थायी समाधान का सत्यापन करता है।",
    heroCtaLogin: "आधिकारिक लॉग इन / डेमो",
    heroCtaPortal: "मेरा पोर्टल खोलें",
    linkRootCause: "मूल कारण विश्लेषण देखें",
    linkIntegrity: "निराकरण गुणवत्ता संकेत",
    recordsLabel: "रिकॉर्ड",
    casesLabel: "प्रकरण",
    guidelineHeading: "संचालन एवं शासन दिशानिर्देश",
    capabilitiesHeading: "मंच की प्रमुख क्षमताएं",
    aboutHeading: "हमारे बारे में — निदान मंच",
    aboutP1:
      "निदान (शिकायत मूल-कारण विश्लेषण एवं पुनरावृत्ति रोकथाम मंच) का उद्देश्य लोक सेवा विभागों को केवल टिकट बंद करने से आगे बढ़ाकर समस्या के स्थायी समाधान की दिशा में सक्षम बनाना है।",
    aboutP2:
      "बार-बार आने वाली नागरिक शिकायतों को अलग-अलग टिकट मानने के बजाय, निदान प्रशासक, विभागीय अधिकारी और डेटा विश्लेषक को एक सुरक्षित मंच पर जोड़ता है—जहां हिंदी, अंग्रेज़ी और हिंग्लिश शिकायतों का विश्लेषण, निराकरण गुणवत्ता जांच और हस्तक्षेप प्रभाव सत्यापन किया जाता है।",
    aboutCards: [
      {
        title: "तीन भूमिका-आधारित पोर्टल",
        desc: "प्रशासक उपयोगकर्ता, विभाग और सिस्टम स्वास्थ्य का प्रबंधन करते हैं; विभागीय अधिकारी प्रकरणों की जांच व निवारण स्वीकृत करते हैं; विश्लेषक डेटा गुणवत्ता व पैटर्न जांचते हैं।",
      },
      {
        title: "डिज़ाइन द्वारा गोपनीयता एवं सुरक्षा",
        desc: "विश्लेषण से पहले सभी व्यक्तिगत पहचान (फोन, 12-अंकीय आईडी, ईमेल, पता, नाम) हटा दिए जाते हैं। किसी अधिकारी की व्यक्तिगत रैंकिंग या स्वचालित दंडात्मक कार्रवाई नहीं की जाती।",
      },
      {
        title: "मापने योग्य निवारण चक्र",
        desc: "पहचान → निदान → प्राथमिकता → कार्रवाई → सत्यापन चक्र के साथ 8-सप्ताह पूर्व/पश्चात तुलनात्मक प्रभाव मापन।",
      },
    ],
    fbHeading: "प्रतिक्रिया दर्ज करें",
    fbSub: "निदान के कार्यप्रवाह, दिशानिर्देशों या उपयोगिता पर अपने सुझाव साझा करें।",
    fbNameLabel: "आपका नाम (वैकल्पिक)",
    fbNamePlaceholder: "उदा. अ. नागरिक",
    fbTopicLabel: "विषय",
    fbTopics: ["मंच की उपयोगिता", "दिशानिर्देश एवं शासन", "डेटा एवं विश्लेषण", "सामान्य"],
    fbMsgLabel: "प्रतिक्रिया संदेश",
    fbMsgPlaceholder: "अपनी प्रतिक्रिया यहां लिखें...",
    fbSubmit: "प्रतिक्रिया भेजें",
    fbSubmitting: "भेजा जा रहा है...",
    fbMinErr: "कृपया प्रतिक्रिया के लिए कम से कम 5 अक्षर लिखें।",
    fbNetErr: "अभी प्रतिक्रिया दर्ज नहीं हो सकी। कृपया पुनः प्रयास करें।",
    footer: "निदान — शिकायत मूल-कारण विश्लेषण एवं पुनरावृत्ति रोकथाम मंच · कृत्रिम डेमो प्रोटोटाइप",
    guidelines: [
      {
        step: "01. पहले व्यक्तिगत जानकारी हटाना",
        desc: "विश्लेषण या लॉगिंग से पहले फोन नंबर, 12-अंकीय आईडी, ईमेल, पता और नाम स्वतः हटा दिए जाते हैं।",
      },
      {
        step: "02. कार्रवाई से पहले प्रमाण",
        desc: "प्रकरण बनाने के लिए 45 दिनों में कम से कम 3 अलग शिकायतकर्ता आवश्यक हैं; एक ही व्यक्ति की बार-बार शिकायत संख्या नहीं बढ़ाती।",
      },
      {
        step: "03. मानव-निर्णय आधारित",
        desc: "सिस्टम द्वारा सुझाए गए मूल कारणों की समीक्षा और सत्यापन (स्वीकार, अस्वीकार या संशोधन) अधिकृत अधिकारी करते हैं।",
      },
      {
        step: "04. प्रक्रिया-स्तरीय गुणवत्ता",
        desc: "निराकरण गुणवत्ता स्कोर कार्यालय/प्रक्रिया स्तर पर (n ≥ 5 गोपनीयता नियम सहित) आंका जाता है, किसी व्यक्ति की रैंकिंग नहीं।",
      },
      {
        step: "05. स्पष्ट प्रभाव चेतावनी",
        desc: "पूर्व/पश्चात और DiD तुलनाएं केवल संकेतक अवलोकित परिवर्तन हैं, कारण-प्रभाव प्रमाण नहीं।",
      },
    ],
    capabilities: [
      {
        title: "पुनरावृत्ति समस्या प्रकरण",
        desc: "हिंदी, अंग्रेज़ी और हिंग्लिश शिकायतों में समान पैटर्न पहचानता है और डुप्लिकेट गिनती रोकता है।",
      },
      {
        title: "मूल कारण विश्लेषण",
        desc: "संपत्ति खराबी, क्षमता कमी, प्रक्रिया, स्टाफ, जानकारी या नीतिगत अंतर की पहचान कर अधिकारी सत्यापन हेतु प्रस्तुत करता है।",
      },
      {
        title: "निराकरण गुणवत्ता जांच",
        desc: "बूमरैंग शिकायतें, बलपूर्वक बंदी, टेम्पलेट टिप्पणी और बेमेल उत्तर की कार्यालय-स्तरीय पहचान।",
      },
      {
        title: "प्रारंभिक चेतावनी प्रणाली",
        desc: "वार्ड और सेवा स्तर पर अचानक शिकायत वृद्धि और बहु-वार्ड नीतिगत संकेतों को समय रहते चिह्नित करता है।",
      },
      {
        title: "भौगोलिक बुद्धिमत्ता",
        desc: "मध्य प्रदेश के कृत्रिम जिलों का इंटरैक्टिव मानचित्र और सुलभ हॉटस्पॉट तालिका।",
      },
      {
        title: "प्रभाव सत्यापन",
        desc: "निवारक हस्तक्षेप से पहले और बाद की शिकायत प्रवृत्ति की नियंत्रित वार्ड से तुलना।",
      },
    ],
    slides: [
      {
        image: "/images/civic-inspection.jpg",
        alt: "पेयजल पाइपलाइन का निरीक्षण करते नगर निगम अभियंता और तकनीशियन",
        title: "पुनरावृत्ति पैटर्न एवं बूमरैंग पहचान",
        caption: "कृत्रिम वार्डों में स्थायी मरम्मत ट्रैकिंग (45 दिनों में ≥3 अलग शिकायतकर्ता)।",
        tag: "पहचान एवं निदान",
      },
      {
        image: "/images/hero-bg.jpg",
        alt: "सार्वजनिक प्रशासन भवन का बाहरी दृश्य",
        title: "कार्यालय-स्तरीय निराकरण गुणवत्ता निगरानी",
        caption: "बूमरैंग दर, बलपूर्वक बंदी और टेम्पलेट टिप्पणियों की k-गोपनीयता (n ≥ 5) सहित निगरानी।",
        tag: "निराकरण गुणवत्ता",
      },
      {
        image: "/images/civic-inspection.jpg",
        alt: "निवारक बुनियादी ढांचा रखरखाव सत्यापन",
        title: "निवारक हस्तक्षेप प्रभाव (8 सप्ताह DiD)",
        caption: "नियंत्रित वार्डों की तुलना में हस्तक्षेप से पहले और बाद के शिकायत परिवर्तन का संकेतक आकलन।",
        tag: "कार्रवाई एवं सत्यापन",
      },
    ],
  },
};

const CAPABILITY_ICONS = [FolderKanban, Activity, ShieldCheck, AlertTriangle, MapPin, BarChart3];

export const HomePage: React.FC = () => {
  const { user } = useAuth();
  const { lang, setLang } = useLang();
  const { theme, toggleTheme } = useTheme();
  const c = COPY[lang];

  const [slideIdx, setSlideIdx] = useState(0);
  const [fbName, setFbName] = useState("");
  const [fbTopic, setFbTopic] = useState(c.fbTopics[0]);
  const [fbMessage, setFbMessage] = useState("");
  const [fbStatus, setFbStatus] = useState<string | null>(null);
  const [fbSubmitting, setFbSubmitting] = useState(false);
  const [kpis, setKpis] = useState<{
    total_complaints: number;
    active_issue_cases: number;
  } | null>(null);

  useEffect(() => {
    setFbTopic(c.fbTopics[0]);
  }, [lang]);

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
      setFbStatus(c.fbMinErr);
      return;
    }
    setFbSubmitting(true);
    setFbStatus(null);
    try {
      const res = await api.post<{ message: string }>("/public/feedback", {
        name: fbName.trim() || "Visitor",
        topic: fbTopic,
        message: fbMessage.trim(),
      });
      setFbStatus(res.data.message);
      setFbName("");
      setFbMessage("");
    } catch {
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
              <div className="text-lg font-bold text-[#0284C7] dark:text-sky-400 sm:text-xl">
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
              className="absolute right-4 inline-flex items-center gap-1.5 rounded bg-[#0284C7] px-3.5 py-1.5 text-xs font-bold text-white hover:bg-[#0369A1] lg:right-6"
            >
              <LogIn className="h-3.5 w-3.5" aria-hidden="true" />
              {user ? c.navPortal : c.navLogin}
            </Link>
          </div>
        </nav>
      </header>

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
            <span className="text-[#0284C7]">{c.heroHighlight}</span> {c.heroRest}
          </h1>
          <div className="mt-3 h-1 w-20 rounded bg-[#0284C7]" />

          <div className="mt-8 grid grid-cols-1 items-center gap-10 lg:grid-cols-12">
            <div className="text-left lg:col-span-6">
              <p className="text-base leading-relaxed text-slate-800 sm:text-lg">{c.heroDesc}</p>

              <div className="mt-7 flex flex-wrap gap-3">
                <Link
                  to={user ? getPortalHome(user.role) : "/login"}
                  className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#0284C7] px-6 py-3 text-sm font-bold text-white shadow-sm hover:bg-[#0369A1]"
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
                    <span className="rounded bg-[#0284C7] px-2.5 py-0.5 text-[11px] font-bold tracking-wider text-white">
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
                  className="absolute left-3 top-1/2 -translate-y-1/2 rounded-full bg-slate-900/70 p-2 text-white hover:bg-slate-900"
                  aria-label="Previous slide"
                >
                  <ChevronLeft className="h-4 w-4" />
                </button>
                <button
                  type="button"
                  onClick={() => setSlideIdx((i) => (i + 1) % c.slides.length)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 rounded-full bg-slate-900/70 p-2 text-white hover:bg-slate-900"
                  aria-label="Next slide"
                >
                  <ChevronRight className="h-4 w-4" />
                </button>

                <div className="absolute bottom-3 right-5 flex gap-1.5">
                  {c.slides.map((_, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => setSlideIdx(idx)}
                      aria-label={`Slide ${idx + 1}`}
                      className={`h-2 rounded-full transition-all ${
                        idx === slideIdx ? "w-5 bg-[#0284C7]" : "w-2 bg-white/60"
                      }`}
                    />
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
              <div className="text-sm font-bold text-[#0284C7]">{g.step}</div>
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
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-sky-50 text-[#0284C7]">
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
                <h3 className="text-sm font-bold text-[#0284C7]">{ac.title}</h3>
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
                value={fbMessage}
                onChange={(e) => setFbMessage(e.target.value)}
                placeholder={c.fbMsgPlaceholder}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0284C7] focus:outline-none"
              />
            </div>
            <div className="flex items-center gap-4 sm:col-span-2">
              <button
                type="submit"
                disabled={fbSubmitting}
                className="rounded-lg bg-[#0284C7] px-5 py-2.5 text-sm font-bold text-white hover:bg-[#0369A1] disabled:opacity-60"
              >
                {fbSubmitting ? c.fbSubmitting : c.fbSubmit}
              </button>
              {fbStatus && (
                <span role="status" className="text-sm font-medium text-emerald-700">
                  {fbStatus}
                </span>
              )}
            </div>
          </form>
        </div>
      </section>

      <footer className="border-t border-slate-200 bg-white py-5 text-center text-xs text-slate-500">
        {c.footer}
      </footer>
      </div>
    </div>
  );
};
