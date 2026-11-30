import React, { useEffect, useState } from "react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useLang } from "../context/LangContext";
import { Badge, Card, ErrorState, PageHeader, SkeletonBlock } from "../components/UI";

const CAUSE_OPTIONS = [
  "ASSET_FAILURE",
  "CAPACITY_GAP",
  "PROCESS_GAP",
  "STAFF_RESOURCE",
  "INFORMATION_GAP",
  "POLICY_GAP",
];

interface RootCauseItem {
  issue_id: string;
  title: string;
  district: string;
  ward: string;
  department: string;
  related_complaints: number;
  predicted_cause: string;
  verified_cause: string | null;
  confidence: number;
  insufficient_evidence: boolean;
  status_label: string;
  evidence_summary: string;
  recommended_action: string;
}

export const RootCausePage: React.FC = () => {
  const { hasRole } = useAuth();
  const { bi } = useLang();
  const [items, setItems] = useState<RootCauseItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [commentById, setCommentById] = useState<Record<string, string>>({});
  const [modifyById, setModifyById] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<RootCauseItem[]>("/root-cause");
      setItems(res.data);
    } catch {
      setError("Failed to load Root Cause predictions.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const submitDecision = async (issueId: string, decision: "Accept" | "Reject" | "Modify") => {
    setNotice(null);
    try {
      await api.post(`/root-cause/${issueId}/feedback`, {
        decision,
        modified_cause: decision === "Modify" ? modifyById[issueId] || "PROCESS_GAP" : undefined,
        comments: commentById[issueId] || "",
      });
      setNotice(`Recorded '${decision}' verification for ${issueId}.`);
      void load();
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        "Unable to submit feedback.";
      setNotice(msg);
    }
  };

  return (
    <div>
      <PageHeader
        title={bi("Root Cause Intelligence & Human Verification", "मूल कारण विश्लेषण एवं मानव सत्यापन")}
        description={bi(
          "Automated system hypotheses are clearly separated from verified findings. Officials must review and verify before action.",
          "सिस्टम की परिकल्पनाएं सत्यापित निष्कर्षों से अलग दिखाई जाती हैं। कार्रवाई से पहले अधिकारी समीक्षा आवश्यक है।"
        )}
      />

      {notice && (
        <div role="status" className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-900">
          {notice}
        </div>
      )}
      {error && <ErrorState message={error} onRetry={() => void load()} />}
      {loading && <SkeletonBlock rows={6} />}

      {!loading && (
        <div className="space-y-4">
          {items.map((item) => (
            <Card
              key={item.issue_id}
              title={`${item.issue_id} · ${item.title}`}
              subtitle={`${item.department} · ${item.district} (${item.ward}) · ${item.related_complaints} complaints`}
              action={
                <div className="flex items-center gap-2">
                  <Badge variant={item.status_label === "Verified Finding" ? "emerald" : "amber"}>
                    {item.status_label}
                  </Badge>
                  <Badge variant="blue">
                    {item.verified_cause ?? item.predicted_cause} ({(item.confidence * 100).toFixed(0)}%)
                  </Badge>
                </div>
              }
            >
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                <div className="space-y-2 text-xs text-slate-700">
                  <p>
                    <strong>Supporting Evidence:</strong> {item.evidence_summary}
                  </p>
                  <p className="rounded-lg bg-slate-50 p-2.5">
                    <strong>Suggested Prevention Action:</strong> {item.recommended_action}
                  </p>
                </div>

                {hasRole("Administrator", "Department Official") ? (
                  <div className="space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                      <div>
                        <label htmlFor={`mod-${item.issue_id}`} className="block text-[11px] font-semibold text-slate-600">
                          Override Cause (if Modifying)
                        </label>
                        <select
                          id={`mod-${item.issue_id}`}
                          value={modifyById[item.issue_id] ?? item.predicted_cause}
                          onChange={(e) =>
                            setModifyById((prev) => ({ ...prev, [item.issue_id]: e.target.value }))
                          }
                          className="mt-1 w-full rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                        >
                          {CAUSE_OPTIONS.map((opt) => (
                            <option key={opt} value={opt}>
                              {opt}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label htmlFor={`cmt-${item.issue_id}`} className="block text-[11px] font-semibold text-slate-600">
                          Verification Comments
                        </label>
                        <input
                          id={`cmt-${item.issue_id}`}
                          type="text"
                          value={commentById[item.issue_id] ?? ""}
                          onChange={(e) =>
                            setCommentById((prev) => ({ ...prev, [item.issue_id]: e.target.value }))
                          }
                          placeholder="Field inspection notes..."
                          className="mt-1 w-full rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                        />
                      </div>
                    </div>
                    <div className="flex flex-wrap gap-2 pt-1">
                      <button
                        type="button"
                        onClick={() => void submitDecision(item.issue_id, "Accept")}
                        className="rounded bg-emerald-600 px-3 py-1 text-xs font-semibold text-white hover:bg-emerald-700"
                      >
                        Accept Suggestion
                      </button>
                      <button
                        type="button"
                        onClick={() => void submitDecision(item.issue_id, "Modify")}
                        className="rounded bg-slate-800 px-3 py-1 text-xs font-semibold text-white hover:bg-slate-900"
                      >
                        Modify Root Cause
                      </button>
                      <button
                        type="button"
                        onClick={() => void submitDecision(item.issue_id, "Reject")}
                        className="rounded bg-red-600 px-3 py-1 text-xs font-semibold text-white hover:bg-red-700"
                      >
                        Reject Suggestion
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="flex items-center rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-500">
                    Read-only view (Analyst role). Department Officials or Administrators can submit verification decisions.
                  </div>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};
