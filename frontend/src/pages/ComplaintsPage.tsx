import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { ChevronLeft, ChevronRight, FileSpreadsheet, Search, Upload } from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useLang } from "../context/LangContext";
import { ComplaintDetailModal } from "../components/ComplaintDetailModal";
import { Badge, Card, EmptyState, ErrorState, PageHeader, SkeletonBlock } from "../components/UI";
import type { ComplaintDetail, ComplaintItem } from "../types/domain";
import { closureBadgeVariant } from "../utils/badges";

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
                aria-label="Upload CSV or Excel complaint batch"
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
                  <th scope="col" className="py-2.5 pr-3">{bi("Complaint ID", "शिकायत आईडी")}</th>
                  <th scope="col" className="py-2.5 pr-3">{bi("Department", "विभाग")}</th>
                  <th scope="col" className="py-2.5 pr-3">{bi("District", "जिला")}</th>
                  <th scope="col" className="py-2.5 pr-3">{bi("Category", "श्रेणी")}</th>
                  <th scope="col" className="py-2.5 pr-3">{bi("Submission Date", "दर्ज तिथि")}</th>
                  <th scope="col" className="py-2.5 pr-3">{bi("Status", "स्थिति")}</th>
                  <th scope="col" className="py-2.5 pr-3">{bi("Location", "स्थान")}</th>
                  <th scope="col" className="py-2.5">{bi("Actions", "कार्रवाई")}</th>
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
                      <Badge variant={closureBadgeVariant(c.closure_type, c.status)}>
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
                        {bi("Inspect", "जांचें")}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-xs text-slate-600">
            <span>
              {bi(
                `Showing page ${page} of ${totalPages} (${total} total records)`,
                `पृष्ठ ${page} / ${totalPages} (कुल ${total} रिकॉर्ड)`
              )}
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
                className="inline-flex items-center gap-1 rounded border border-slate-200 px-2.5 py-1 disabled:opacity-40"
              >
                <ChevronLeft className="h-3.5 w-3.5" /> {bi("Prev", "पिछला")}
              </button>
              <button
                type="button"
                disabled={page >= totalPages}
                onClick={() => setPage((p) => p + 1)}
                className="inline-flex items-center gap-1 rounded border border-slate-200 px-2.5 py-1 disabled:opacity-40"
              >
                {bi("Next", "अगला")} <ChevronRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        </Card>
      )}

      {detail && <ComplaintDetailModal detail={detail} onClose={() => setDetail(null)} />}
    </div>
  );
};
