import React, { useEffect, useState } from "react";
import { api } from "../lib/api";
import { useLang } from "../context/LangContext";
import { Badge, Card, ErrorState, PageHeader, SkeletonBlock } from "../components/UI";

interface IntegrityRecord {
  department: string;
  unit_name: string;
  total_closed: number;
  suppressed: boolean;
  cis_score: number | null;
  band: string | null;
  boomerang_rate: number | null;
  force_closure_rate: number | null;
  template_remark_rate: number | null;
  mismatch_rate: number | null;
  explanation: string;
}

interface IntegrityResponse {
  overall_cis_score: number | null;
  reopened_complaints: number;
  governance_note: string;
  records: IntegrityRecord[];
}

export const ClosureIntegrityPage: React.FC = () => {
  const { bi } = useLang();
  const [data, setData] = useState<IntegrityResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<IntegrityResponse>("/closure-integrity")
      .then((res) => setData(res.data))
      .catch(() => setError("Failed to load Closure Integrity metrics."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <SkeletonBlock rows={6} />;
  if (error || !data) return <ErrorState message={error ?? "No data"} />;

  return (
    <div>
      <PageHeader
        title={bi("Closure Integrity Analysis", "निराकरण गुणवत्ता विश्लेषण")}
        description={bi(
          "Office and process-level quality signals (boomerang rate, force-closure, template remarks, remark mismatch).",
          "कार्यालय एवं प्रक्रिया-स्तरीय गुणवत्ता संकेत (बूमरैंग दर, बलपूर्वक बंदी, टेम्पलेट टिप्पणी, बेमेल उत्तर)।"
        )}
      />

      <div className="mb-6 rounded-xl border border-sky-200 bg-sky-50 px-4 py-3 text-xs font-medium text-sky-950">
        {data.governance_note} Counts below 5 are suppressed for k-anonymity.
      </div>

      <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-xs text-slate-500">Overall Closure Integrity Score</div>
          <div className="mt-1 text-2xl font-bold text-slate-900">
            {data.overall_cis_score !== null ? `${data.overall_cis_score} / 100` : "N/A"}
          </div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="text-xs text-slate-500">Reopened Complaints</div>
          <div className="mt-1 text-2xl font-bold text-slate-900">{data.reopened_complaints}</div>
        </div>
      </div>

      <Card title="Department & Unit Closure Integrity Table">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th scope="col" className="py-2 pr-3">Department</th>
                <th scope="col" className="py-2 pr-3">Unit (Ward)</th>
                <th scope="col" className="py-2 pr-3">Closed (n)</th>
                <th scope="col" className="py-2 pr-3">CIS Score</th>
                <th scope="col" className="py-2 pr-3">Band</th>
                <th scope="col" className="py-2 pr-3">Boomerang</th>
                <th scope="col" className="py-2 pr-3">Force Close</th>
                <th scope="col" className="py-2 pr-3">Template Remark</th>
                <th scope="col" className="py-2">Mismatch</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.records.map((r, idx) => (
                <tr key={`${r.department}-${r.unit_name}-${idx}`}>
                  <td className="py-2 pr-3 font-medium">{r.department}</td>
                  <td className="py-2 pr-3">{r.unit_name}</td>
                  <td className="py-2 pr-3">{r.total_closed}</td>
                  {r.suppressed ? (
                    <td colSpan={6} className="py-2 text-slate-500">
                      <Badge variant="amber">SUPPRESSED (n&lt;5)</Badge> {r.explanation}
                    </td>
                  ) : (
                    <>
                      <td className="py-2 pr-3 font-bold text-slate-900">{r.cis_score}</td>
                      <td className="py-2 pr-3">
                        <Badge
                          variant={
                            r.band === "healthy" ? "emerald" : r.band === "watch" ? "amber" : "red"
                          }
                        >
                          {r.band?.toUpperCase()}
                        </Badge>
                      </td>
                      <td className="py-2 pr-3">{((r.boomerang_rate ?? 0) * 100).toFixed(1)}%</td>
                      <td className="py-2 pr-3">{((r.force_closure_rate ?? 0) * 100).toFixed(1)}%</td>
                      <td className="py-2 pr-3">{((r.template_remark_rate ?? 0) * 100).toFixed(1)}%</td>
                      <td className="py-2">{((r.mismatch_rate ?? 0) * 100).toFixed(1)}%</td>
                    </>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
