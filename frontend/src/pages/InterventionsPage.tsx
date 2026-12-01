import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useLang } from "../context/LangContext";
import { Badge, Card, ErrorState, PageHeader, SkeletonBlock } from "../components/UI";

interface InterventionItem {
  intervention_id: string;
  related_issue_id: string | null;
  root_cause: string;
  recommended_action: string;
  department: string;
  location: string;
  control_ward: string;
  service_category: string;
  start_date: string;
  expected_completion: string;
  actual_completion: string | null;
  progress_pct: number;
  status: string;
}

export const InterventionsPage: React.FC = () => {
  const { hasRole } = useAuth();
  const { bi } = useLang();
  const [items, setItems] = useState<InterventionItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [actionText, setActionText] = useState("");
  const [ward, setWard] = useState("SYN-W01");
  const [dept, setDept] = useState("Public Health Engineering");

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<InterventionItem[]>("/v2/interventions");
      setItems(res.data);
    } catch {
      setError("Failed to load interventions.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const updateStatus = async (id: string, status: string, progress_pct?: number) => {
    try {
      await api.patch(`/interventions/${id}`, { status, progress_pct });
      void load();
    } catch {
      setError("Unable to update intervention.");
    }
  };

  const createIntervention = async (e: React.FormEvent) => {
    e.preventDefault();
    if (actionText.trim().length < 5) return;
    try {
      await api.post("/v2/interventions", {
        recommended_action: actionText.trim(),
        department: dept,
        ward,
        start_date: "2026-11-30",
        expected_completion: "2026-12-30",
      });
      setActionText("");
      setShowCreate(false);
      void load();
    } catch {
      setError("Unable to create intervention.");
    }
  };

  return (
    <div>
      <PageHeader
        title={bi("Intervention Tracker", "हस्तक्षेप ट्रैकर")}
        description={bi(
          "Track preventive actions from recommendation through approval, field execution, and completion.",
          "सिफारिश से लेकर स्वीकृति, क्षेत्रीय क्रियान्वयन और पूर्णता तक निवारक कार्रवाइयों को ट्रैक करें।"
        )}
        actions={
          hasRole("Administrator", "Department Official") && (
            <button
              type="button"
              onClick={() => setShowCreate((s) => !s)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-emerald-700"
            >
              <Plus className="h-4 w-4" /> Log Intervention
            </button>
          )
        }
      />

      {showCreate && (
        <Card title="New Preventive Intervention" className="mb-6">
          <form onSubmit={(e) => void createIntervention(e)} className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="sm:col-span-3">
              <label htmlFor="iv-action" className="block text-xs font-semibold text-slate-600">
                Recommended Preventive Action
              </label>
              <input
                id="iv-action"
                type="text"
                required
                minLength={5}
                value={actionText}
                onChange={(e) => setActionText(e.target.value)}
                placeholder="e.g. Replace corroded main pipeline valve in SYN-W01"
                className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label htmlFor="iv-dept" className="block text-xs font-semibold text-slate-600">Department</label>
              <select
                id="iv-dept"
                value={dept}
                onChange={(e) => setDept(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
              >
                <option value="Public Health Engineering">Public Health Engineering</option>
                <option value="Energy">Energy</option>
                <option value="Urban Administration">Urban Administration</option>
              </select>
            </div>
            <div>
              <label htmlFor="iv-ward" className="block text-xs font-semibold text-slate-600">Ward</label>
              <input
                id="iv-ward"
                type="text"
                value={ward}
                onChange={(e) => setWard(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
              />
            </div>
            <div className="flex items-end">
              <button type="submit" className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white">
                Save Intervention
              </button>
            </div>
          </form>
        </Card>
      )}

      {error && <ErrorState message={error} onRetry={() => void load()} />}
      {loading && <SkeletonBlock rows={5} />}

      {!loading && (
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th scope="col" className="py-2.5 pr-3">ID</th>
                  <th scope="col" className="py-2.5 pr-3">Action</th>
                  <th scope="col" className="py-2.5 pr-3">Dept / Location</th>
                  <th scope="col" className="py-2.5 pr-3">Root Cause</th>
                  <th scope="col" className="py-2.5 pr-3">Progress</th>
                  <th scope="col" className="py-2.5 pr-3">Status</th>
                  <th scope="col" className="py-2.5">Manage</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {items.map((iv) => (
                  <tr key={iv.intervention_id}>
                    <td className="py-2.5 pr-3 font-semibold">{iv.intervention_id}</td>
                    <td className="py-2.5 pr-3 text-slate-900">{iv.recommended_action}</td>
                    <td className="py-2.5 pr-3">{iv.department} ({iv.location})</td>
                    <td className="py-2.5 pr-3">{iv.root_cause}</td>
                    <td className="py-2.5 pr-3">{iv.progress_pct}%</td>
                    <td className="py-2.5 pr-3">
                      <Badge
                        variant={
                          iv.status === "Completed"
                            ? "emerald"
                            : iv.status === "Rejected"
                            ? "red"
                            : "amber"
                        }
                      >
                        {iv.status}
                      </Badge>
                    </td>
                    <td className="py-2.5">
                      {hasRole("Administrator", "Department Official") ? (
                        <div className="flex flex-wrap gap-1">
                          {iv.status === "Pending Approval" && (
                            <button
                              type="button"
                              onClick={() => void updateStatus(iv.intervention_id, "Approved", 20)}
                              className="rounded bg-emerald-600 px-2 py-1 text-[11px] font-semibold text-white"
                            >
                              Approve
                            </button>
                          )}
                          {(iv.status === "Approved" || iv.status === "In Progress") && (
                            <button
                              type="button"
                              onClick={() => void updateStatus(iv.intervention_id, "Completed", 100)}
                              className="rounded bg-slate-900 px-2 py-1 text-[11px] font-semibold text-white"
                            >
                              Complete
                            </button>
                          )}
                          {iv.status === "Pending Approval" && (
                            <button
                              type="button"
                              onClick={() => void updateStatus(iv.intervention_id, "Rejected", 0)}
                              className="rounded bg-red-600 px-2 py-1 text-[11px] font-semibold text-white"
                            >
                              Reject
                            </button>
                          )}
                        </div>
                      ) : (
                        <span className="text-slate-400">Read-only</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
};
