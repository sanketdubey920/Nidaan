import React, { useCallback, useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useLang } from "../../context/LangContext";
import { Badge, Card, EmptyState, ErrorState, PageHeader, SkeletonBlock } from "../../components/UI";

interface DatasetItem {
  id: number;
  filename: string;
  uploaded_by: string;
  total_rows: number;
  processed_rows: number;
  failed_rows: number;
  pii_redactions: number;
  status: string;
  created_at: string;
}

export const AdminDatasetsPage: React.FC = () => {
  const { bi } = useLang();
  const [items, setItems] = useState<DatasetItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    api
      .get<DatasetItem[]>("/admin/datasets")
      .then((res) => setItems(res.data))
      .catch(() => setError(bi("Failed to load uploaded datasets.", "अपलोड किए गए डेटासेट लोड करने में विफल।")))
      .finally(() => setLoading(false));
  }, [bi]);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) return <SkeletonBlock rows={4} />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  return (
    <div>
      <PageHeader
        title={bi("Dataset Management", "डेटासेट प्रबंधन")}
        description={bi(
          "Monitor uploaded datasets, PII redaction counts, processing status, and validation errors.",
          "अपलोड किए गए डेटासेट, पीआईआई सुधार संख्या, प्रोसेसिंग स्थिति और त्रुटियों की निगरानी करें।"
        )}
      />
      {items.length === 0 ? (
        <EmptyState
          title={bi("No datasets uploaded", "कोई डेटासेट अपलोड नहीं है")}
          message={bi("CSV or Excel complaint batches uploaded by Analysts will appear here.", "विश्लेषकों द्वारा अपलोड किए गए CSV या Excel बैच यहां दिखाई देंगे।")}
        />
      ) : (
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th scope="col" className="py-2 pr-3">{bi("Filename", "फ़ाइल नाम")}</th>
                  <th scope="col" className="py-2 pr-3">{bi("Uploaded By", "अपलोडकर्ता")}</th>
                  <th scope="col" className="py-2 pr-3">{bi("Processed / Total", "संसाधित / कुल")}</th>
                  <th scope="col" className="py-2 pr-3">{bi("PII Redacted", "पीआईआई हटाया गया")}</th>
                  <th scope="col" className="py-2 pr-3">{bi("Status", "स्थिति")}</th>
                  <th scope="col" className="py-2">{bi("Date", "तिथि")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {items.map((d) => (
                  <tr key={d.id}>
                    <td className="py-2 pr-3 font-semibold">{d.filename}</td>
                    <td className="py-2 pr-3">{d.uploaded_by}</td>
                    <td className="py-2 pr-3">{d.processed_rows} / {d.total_rows}</td>
                    <td className="py-2 pr-3">{d.pii_redactions}</td>
                    <td className="py-2 pr-3"><Badge variant="emerald">{d.status}</Badge></td>
                    <td className="py-2 text-slate-500">{d.created_at.slice(0, 10)}</td>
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
