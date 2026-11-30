import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { Badge, Card, ErrorState, PageHeader, SkeletonBlock } from "../components/UI";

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
  const basePath = user?.role === "Department Official" ? "/official" : "/analyst";
  const { issueId } = useParams();
  const [data, setData] = useState<IssueDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!issueId) return;
    setLoading(true);
    api
      .get<IssueDetail>(`/issue-cases/${issueId}`)
      .then((res) => setData(res.data))
      .catch(() => setError("Unable to load Issue Case detail."))
      .finally(() => setLoading(false));
  }, [issueId]);

  if (loading) return <SkeletonBlock rows={6} />;
  if (error || !data) return <ErrorState message={error ?? "Issue Case not found."} />;

  return (
    <div>
      <div className="mb-3">
        <Link to={`${basePath}/issue-cases`} className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 hover:underline">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Issue Cases
        </Link>
      </div>
      <PageHeader
        title={`${data.issue_id} — ${data.title}`}
        description={data.why_text}
        actions={
          <div className="flex gap-2">
            <Badge variant="emerald">Priority: {data.priority_label} ({data.priority_score})</Badge>
            <Badge variant="blue">{data.status}</Badge>
          </div>
        }
      />

      <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card title="Geographic & Departmental Overview">
          <dl className="grid grid-cols-2 gap-3 text-xs">
            <div>
              <dt className="text-slate-500">District</dt>
              <dd className="font-semibold text-slate-900">{data.district}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Ward / Location</dt>
              <dd className="font-semibold text-slate-900">{data.location}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Department</dt>
              <dd className="font-semibold text-slate-900">{data.department}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Service Category</dt>
              <dd className="font-semibold text-slate-900">{data.service_category}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Distinct Complainants</dt>
              <dd className="font-semibold text-slate-900">{data.distinct_complainants}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Boomerang Count</dt>
              <dd className="font-semibold text-slate-900">{data.boomerang_count}</dd>
            </div>
          </dl>
        </Card>

        <Card
          title="Root Cause Analysis & Recommended Action"
          action={
            <Link to="/root-cause" className="text-xs font-semibold text-emerald-700 hover:underline">
              Verify in Root Cause Module &rarr;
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
                  (Confidence: {(data.root_cause.confidence * 100).toFixed(0)}%)
                </span>
              </div>
              <p className="text-slate-700">
                <strong>Supporting Evidence:</strong> {data.root_cause.evidence_summary}
              </p>
              <p className="rounded-lg bg-emerald-50 p-3 text-emerald-950">
                <strong>Recommended Prevention Action:</strong> {data.root_cause.recommended_action}
              </p>
            </div>
          ) : (
            <p className="text-xs text-slate-500">No root cause prediction recorded.</p>
          )}
        </Card>
      </div>

      <Card title={`Complaint Timeline & Evidence (${data.related_complaints.length} records)`}>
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
      </Card>
    </div>
  );
};
