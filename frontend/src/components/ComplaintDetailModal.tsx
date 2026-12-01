import React, { useEffect } from "react";
import { X } from "lucide-react";
import { useLang } from "../context/LangContext";
import type { ComplaintDetail } from "../types/domain";

interface ComplaintDetailModalProps {
  detail: ComplaintDetail;
  onClose: () => void;
}

export const ComplaintDetailModal: React.FC<ComplaintDetailModalProps> = ({
  detail,
  onClose,
}) => {
  const { bi } = useLang();

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [onClose]);

  return (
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
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
            aria-label={bi("Close complaint details", "शिकायत विवरण बंद करें")}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="mt-4 space-y-3 text-sm">
          <div>
            <span className="text-xs font-semibold text-slate-500">
              {bi("Description (PII-Redacted)", "विवरण (PII-संशोधित)")}
            </span>
            <p className="mt-1 rounded-lg bg-slate-50 p-3 text-slate-900">{detail.description}</p>
          </div>
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div>
              <span className="font-semibold text-slate-500">{bi("Category:", "श्रेणी:")}</span>{" "}
              {detail.category}
            </div>
            <div>
              <span className="font-semibold text-slate-500">{bi("Status:", "स्थिति:")}</span>{" "}
              {detail.closure_type}
            </div>
            <div>
              <span className="font-semibold text-slate-500">{bi("Submitted:", "दर्ज तिथि:")}</span>{" "}
              {detail.submission_date.slice(0, 10)}
            </div>
            <div>
              <span className="font-semibold text-slate-500">{bi("Resolved:", "निराकरण:")}</span>{" "}
              {detail.resolution_date ? detail.resolution_date.slice(0, 10) : bi("Pending", "लंबित")}
            </div>
          </div>
          {detail.closure_remarks && (
            <div>
              <span className="text-xs font-semibold text-slate-500">
                {bi("Closure Remarks", "निराकरण टिप्पणी")}
              </span>
              <p className="mt-1 rounded-lg border border-slate-200 p-2.5 text-xs text-slate-700">
                {detail.closure_remarks}
              </p>
            </div>
          )}
          <div>
            <span className="text-xs font-semibold text-slate-500">
              {bi(
                `Related Complaints in ${detail.location} (${detail.category})`,
                `${detail.location} (${detail.category}) में संबंधित शिकायतें`
              )}
            </span>
            <ul className="mt-1.5 space-y-1.5">
              {detail.related_complaints.map((r) => (
                <li
                  key={r.complaint_id}
                  className="rounded border border-slate-100 bg-slate-50 px-3 py-2 text-xs"
                >
                  <strong>{r.complaint_id}</strong> ({r.submission_date}) — {r.text}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
};
