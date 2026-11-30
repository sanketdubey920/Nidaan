import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { ChevronLeft, ChevronRight, FileSpreadsheet, Search, Upload, X } from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useLang } from "../context/LangContext";
import { Badge, Card, EmptyState, ErrorState, PageHeader, SkeletonBlock } from "../components/UI";

interface ComplaintItem {
  complaint_id: string;
  department: string;
  district: string;
  category: string;
  submission_date: string;
  status: string;
  closure_type: string;
  location: string;
  text: string;
}

interface ComplaintDetail {
  complaint_id: string;
  description: string;
  category: string;
  department: string;
  district: string;
  location: string;
  submission_date: string;
  resolution_date: string | null;
  status: string;
  closure_type: string;
  closure_remarks: string;
  related_complaints: Array<{
    complaint_id: string;
    submission_date: string;
    status: string;
    text: string;
  }>;
}

export const ComplaintsPage: React.FC = () => {
  const { hasRole } = useAuth();
  const { bi } = useLang();
  const [searchParams] = useSearchParams();
  const [items, setItems] = useState<ComplaintItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [q, setQ] = useState(searchParams.get("q") ?? "");
  const [department, setDepartment] = useState("");
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [detail, setDetail] = useState<ComplaintDetail | null>(null);
  const [uploadMsg, setUploadMsg] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);

  const loadComplaints = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<{ total: number; items: ComplaintItem[] }>("/complaints", {
        params: {
          q: q || undefined,
          department: department || undefined,
          status: status || undefined,
          page,
          page_size: 15,
        },
      });
      setItems(res.data.items);
      setTotal(res.data.total);
    } catch {
      setError("Failed to load complaints.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadComplaints();
  }, [page, department, status]);

  const openDetail = async (id: string) => {
    try {
      const res = await api.get<ComplaintDetail>(`/complaints/${id}`);
      setDetail(res.data);
    } catch {
      setError("Unable to load complaint details.");
    }
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setUploadMsg(null);
    const formData = new FormData();
    formData.append("file", file);
    try {
      const res = await api.post<{ inserted: number; pii_redactions: number }>(
        "/complaints/upload",
        formData,
        { headers: { "Content-Type": "multipart/form-data" } }
      );
      setUploadMsg(
        `Uploaded ${res.data.inserted} complaints (${res.data.pii_redactions} PII fragments redacted).`
      );
      void loadComplaints();
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        "Upload failed.";
      setUploadMsg(msg);
    } finally {
      setUploading(false);
    }
  };

  const totalPages = Math.max(1, Math.ceil(total / 15));

  return (
    <div>
      <PageHeader
        title={bi("Complaint Management", "शिकायत प्रबंधन")}
        description={bi(
          "Search, filter, inspect de-identified complaints, or upload CSV/Excel batches with automatic PII redaction.",
          "अनाम शिकायतें खोजें, फ़िल्टर करें, विवरण देखें या स्वचालित पीआईआई हटाकर CSV/Excel बैच अपलोड करें।"
        )}
        actions={
          hasRole("Administrator", "Analyst") && (
            <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-emerald-700">
              {uploading ? <Upload className="h-4 w-4 animate-bounce" /> : <FileSpreadsheet className="h-4 w-4" />}
              {uploading ? "Uploading..." : "Upload CSV / Excel"}
              <input
                type="file"
                accept=".csv,.xlsx"
                onChange={(e) => void handleUpload(e)}
                className="sr-only"
              />
            </label>
          )
        }
      />

      {uploadMsg && (
        <div role="status" className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-900">
          {uploadMsg}
        </div>
      )}

      <Card className="mb-6">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-4">
          <div className="sm:col-span-2">
            <label htmlFor="cmp-q" className="block text-xs font-semibold text-slate-600">
              Search ID, Text, Ward, or District
            </label>
            <div className="mt-1 flex gap-2">
              <input
                id="cmp-q"
                type="text"
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="e.g. pipeline, SYN-W01, CMP-00001"
                className="w-full rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
              />
              <button
                type="button"
                onClick={() => {
                  setPage(1);
                  void loadComplaints();
                }}
                className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
              >
                <Search className="h-3.5 w-3.5" /> Search
              </button>
            </div>
          </div>
          <div>
            <label htmlFor="cmp-dept" className="block text-xs font-semibold text-slate-600">
              Department
            </label>
            <select
              id="cmp-dept"
              value={department}
              onChange={(e) => {
                setPage(1);
                setDepartment(e.target.value);
              }}
              className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            >
              <option value="">All</option>
              <option value="Public Health Engineering">Public Health Engineering</option>
              <option value="Energy">Energy</option>
              <option value="Urban Administration">Urban Administration</option>
            </select>
          </div>
          <div>
            <label htmlFor="cmp-status" className="block text-xs font-semibold text-slate-600">
              Status
            </label>
            <select
              id="cmp-status"
              value={status}
              onChange={(e) => {
                setPage(1);
                setStatus(e.target.value);
              }}
              className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            >
              <option value="">All</option>
              <option value="OPEN">OPEN</option>
              <option value="CLOSED">CLOSED</option>
            </select>
          </div>
        </div>
      </Card>

      {error && <ErrorState message={error} onRetry={() => void loadComplaints()} />}
      {loading && <SkeletonBlock rows={6} />}

      {!loading && items.length === 0 && (
        <EmptyState title="No complaints found" message="Adjust your search or filter criteria." />
      )}

      {!loading && items.length > 0 && (
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th className="py-2.5 pr-3">Complaint ID</th>
                  <th className="py-2.5 pr-3">Department</th>
                  <th className="py-2.5 pr-3">District</th>
                  <th className="py-2.5 pr-3">Category</th>
                  <th className="py-2.5 pr-3">Submission Date</th>
                  <th className="py-2.5 pr-3">Status</th>
                  <th className="py-2.5 pr-3">Location</th>
                  <th className="py-2.5">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {items.map((c) => (
                  <tr key={c.complaint_id} className="hover:bg-slate-50">
                    <td className="py-2.5 pr-3 font-semibold text-slate-900">{c.complaint_id}</td>
                    <td className="py-2.5 pr-3">{c.department}</td>
                    <td className="py-2.5 pr-3">{c.district}</td>
                    <td className="py-2.5 pr-3">{c.category}</td>
                    <td className="py-2.5 pr-3">{c.submission_date}</td>
                    <td className="py-2.5 pr-3">
                      <Badge variant={c.closure_type === "FORCE_CLOSED" ? "red" : c.status === "OPEN" ? "amber" : "emerald"}>
                        {c.closure_type}
                      </Badge>
                    </td>
                    <td className="py-2.5 pr-3">{c.location}</td>
                    <td className="py-2.5">
                      <button
                        type="button"
                        onClick={() => void openDetail(c.complaint_id)}
                        className="font-semibold text-emerald-700 hover:underline"
                      >
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-xs text-slate-600">
            <span>
              Showing page {page} of {totalPages} ({total} total records)
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
                className="inline-flex items-center gap-1 rounded border border-slate-200 px-2.5 py-1 disabled:opacity-40"
              >
                <ChevronLeft className="h-3.5 w-3.5" /> Prev
              </button>
              <button
                type="button"
                disabled={page >= totalPages}
                onClick={() => setPage((p) => p + 1)}
                className="inline-flex items-center gap-1 rounded border border-slate-200 px-2.5 py-1 disabled:opacity-40"
              >
                Next <ChevronRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        </Card>
      )}

      {/* Detail Modal */}
      {detail && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={`Complaint ${detail.complaint_id}`}
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
        >
          <div className="max-h-[85vh] w-full max-w-2xl overflow-y-auto rounded-2xl bg-white p-6 shadow-xl">
            <div className="flex items-start justify-between">
              <div>
                <h2 className="text-lg font-bold text-slate-900">{detail.complaint_id}</h2>
                <p className="text-xs text-slate-500">
                  {detail.department} · {detail.district} ({detail.location})
                </p>
              </div>
              <button
                type="button"
                onClick={() => setDetail(null)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                aria-label="Close complaint details"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="mt-4 space-y-3 text-sm">
              <div>
                <span className="text-xs font-semibold text-slate-500">Description (PII-Redacted)</span>
                <p className="mt-1 rounded-lg bg-slate-50 p-3 text-slate-900">{detail.description}</p>
              </div>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div>
                  <span className="font-semibold text-slate-500">Category:</span> {detail.category}
                </div>
                <div>
                  <span className="font-semibold text-slate-500">Status:</span> {detail.closure_type}
                </div>
                <div>
                  <span className="font-semibold text-slate-500">Submitted:</span>{" "}
                  {detail.submission_date.slice(0, 10)}
                </div>
                <div>
                  <span className="font-semibold text-slate-500">Resolved:</span>{" "}
                  {detail.resolution_date ? detail.resolution_date.slice(0, 10) : "Pending"}
                </div>
              </div>
              {detail.closure_remarks && (
                <div>
                  <span className="text-xs font-semibold text-slate-500">Closure Remarks</span>
                  <p className="mt-1 rounded-lg border border-slate-200 p-2.5 text-xs text-slate-700">
                    {detail.closure_remarks}
                  </p>
                </div>
              )}
              <div>
                <span className="text-xs font-semibold text-slate-500">
                  Related Complaints in {detail.location} ({detail.category})
                </span>
                <ul className="mt-1.5 space-y-1.5">
                  {detail.related_complaints.map((r) => (
                    <li key={r.complaint_id} className="rounded border border-slate-100 bg-slate-50 px-3 py-2 text-xs">
                      <strong>{r.complaint_id}</strong> ({r.submission_date}) — {r.text}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
