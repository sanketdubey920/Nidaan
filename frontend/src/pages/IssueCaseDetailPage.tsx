import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useLang } from "../context/LangContext";
import { Badge, Card, EmptyState, ErrorState, PageHeader, SkeletonBlock } from "../components/UI";

interface IssueDetail {
  issue_id: string;
  title: string;
  department: string;
  district: string;
  location: string;
  service_category: string;
  complaint_count: number;
  distinct_complainants: number;
  boomerang_count: number;
  priority_label: string;
  priority_score: number;
  status: string;
  symptom_loop: boolean;
  why_text: string;
  root_cause: {
    predicted_cause: string;
    verified_cause: string | null;
    confidence: number;
    verification_status: string;
    evidence_summary: string;
    recommended_action: string;
  } | null;
  related_complaints: Array<{
    complaint_id: string;
    created_at: string;
    status: string;
    closure_type: string;
    text: string;
  }>;
}

export const IssueCaseDetailPage: React.FC = () => {
  const { user } = useAuth();
  const { bi } = useLang();
  const basePath = user?.role === "Department Official" ? "/official" : "/analyst";
  const { issueId } = useParams();
  const [data, setData] = useState<IssueDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!issueId) return;
    setLoading(true);
    setError(null);
    api
      .get<IssueDetail>(`/issue-cases/${issueId}`)
      .then((res) => setData(res.data))
      .catch(() => setError(bi("Unable to load Issue Case detail.", "समस्या प्रकरण विवरण लोड करने में असमर्थ।")))
      .finally(() => setLoading(false));
  }, [issueId, bi]);

  if (loading) return <SkeletonBlock rows={6} />;
  if (error || !data) return <ErrorState message={error ?? bi("Issue Case not found.", "समस्या प्रकरण नहीं मिला।")} />;

  return (
    <div>
      <div className="mb-3">
        <Link to={`${basePath}/issue-cases`} className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 hover:underline">
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" /> {bi("Back to Issue Cases", "समस्या प्रकरणों पर वापस जाएं")}
        </Link>
      </div>
      <PageHeader
        title={`${data.issue_id} — ${data.title}`}
        description={data.why_text}
        actions={
          <div className="flex gap-2">
            <Badge variant="emerald">
              {bi("Priority", "प्राथमिकता")}: {data.priority_label} ({data.priority_score})
            </Badge>
            <Badge variant="blue">{data.status}</Badge>
          </div>
        }
      />

      <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card title={bi("Geographic & Departmental Overview", "भौगोलिक एवं विभागीय विवरण")}>
          <dl className="grid grid-cols-2 gap-3 text-xs">
            <div>
              <dt className="text-slate-500">{bi("District", "जिला")}</dt>
              <dd className="font-semibold text-slate-900">{data.district}</dd>
            </div>
            <div>
              <dt className="text-slate-500">{bi("Ward / Location", "वार्ड / स्थान")}</dt>
              <dd className="font-semibold text-slate-900">{data.location}</dd>
            </div>
            <div>
              <dt className="text-slate-500">{bi("Department", "विभाग")}</dt>
              <dd className="font-semibold text-slate-900">{data.department}</dd>
            </div>
            <div>
              <dt className="text-slate-500">{bi("Service Category", "सेवा श्रेणी")}</dt>
              <dd className="font-semibold text-slate-900">{data.service_category}</dd>
            </div>
            <div>
              <dt className="text-slate-500">{bi("Distinct Complainants", "विशिष्ट शिकायतकर्ता")}</dt>
              <dd className="font-semibold text-slate-900">{data.distinct_complainants}</dd>
            </div>
            <div>
              <dt className="text-slate-500">{bi("Boomerang Count", "बूमरैंग संख्या")}</dt>
              <dd className="font-semibold text-slate-900">{data.boomerang_count}</dd>
            </div>
          </dl>
        </Card>

        <Card
          title={bi("Root Cause Analysis & Recommended Action", "मूल कारण विश्लेषण एवं अनुशंसित कार्रवाई")}
          action={
            <Link to={`${basePath}/root-cause`} className="text-xs font-semibold text-emerald-700 hover:underline">
              {bi("Verify in Root Cause Module →", "मूल कारण मॉड्यूल में सत्यापित करें →")}
            </Link>
          }
        >
          {data.root_cause ? (
            <div className="space-y-2.5 text-xs">
              <div className="flex items-center gap-2">
                <Badge variant={data.root_cause.verification_status === "Verified Finding" ? "emerald" : "amber"}>
                  {data.root_cause.verification_status}
                </Badge>
                <span className="font-bold text-slate-900">
                  {data.root_cause.verified_cause ?? data.root_cause.predicted_cause}
                </span>
                <span className="text-slate-500">
                  ({bi("Confidence", "विश्वास स्तर")}: {(data.root_cause.confidence * 100).toFixed(0)}%)
                </span>
              </div>
              <p className="text-slate-700">
                <strong>{bi("Supporting Evidence", "सहायक साक्ष्य")}:</strong> {data.root_cause.evidence_summary}
              </p>
              <p className="rounded-lg bg-emerald-50 p-3 text-emerald-950">
                <strong>{bi("Recommended Prevention Action", "अनुशंसित निवारण कार्रवाई")}:</strong> {data.root_cause.recommended_action}
              </p>
            </div>
          ) : (
            <p className="text-xs text-slate-500">{bi("No root cause prediction recorded.", "कोई मूल कारण पूर्वानुमान दर्ज नहीं है।")}</p>
          )}
        </Card>
      </div>

      <Card title={bi(`Complaint Timeline & Evidence (${data.related_complaints.length} records)`, `शिकायत समयरेखा एवं साक्ष्य (${data.related_complaints.length} रिकॉर्ड)`)}>
        {data.related_complaints.length === 0 ? (
          <EmptyState
            title={bi("No linked complaints", "कोई संबद्ध शिकायत नहीं")}
            message={bi("No complaint timeline records are linked to this Issue Case yet.", "इस समस्या प्रकरण से अभी कोई शिकायत रिकॉर्ड संबद्ध नहीं है।")}
          />
        ) : (
          <ol className="space-y-3 border-l-2 border-slate-200 pl-4">
            {data.related_complaints.map((c) => (
              <li key={c.complaint_id} className="text-xs">
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-slate-900">{c.complaint_id}</span>
                  <span className="text-slate-500">{c.created_at.slice(0, 10)}</span>
                  <Badge variant="slate">{c.closure_type}</Badge>
                </div>
                <p className="mt-1 text-slate-700">{c.text}</p>
              </li>
            ))}
          </ol>
        )}
      </Card>
    </div>
  );
};
