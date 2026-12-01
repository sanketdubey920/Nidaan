import { type LangCode } from "../context/LangContext";

export interface HomeCopy {
  skipToContent: string;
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

export const HOME_COPY: Record<LangCode, HomeCopy> = {
  en: {
    skipToContent: "Skip to main content",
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
    skipToContent: "मुख्य सामग्री पर जाएं",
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
