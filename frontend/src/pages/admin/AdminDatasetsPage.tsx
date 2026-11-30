import React, { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useLang } from "../../context/LangContext";
import { Badge, Card, PageHeader, SkeletonBlock } from "../../components/UI";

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

  useEffect(() => {
    api
      .get<DatasetItem[]>("/admin/datasets")
      .then((res) => setItems(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <SkeletonBlock rows={4} />;

  return (
    <div>
      <PageHeader
        title={bi("Dataset Management", "डेटासेट प्रबंधन")}
        description={bi(
          "Monitor uploaded datasets, PII redaction counts, processing status, and validation errors.",
          "अपलोड किए गए डेटासेट, पीआईआई सुधार संख्या, प्रोसेसिंग स्थिति और त्रुटियों की निगरानी करें।"
        )}
      />
      <Card>
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-200 text-slate-500">
              <th className="py-2 pr-3">Filename</th>
              <th className="py-2 pr-3">Uploaded By</th>
              <th className="py-2 pr-3">Processed / Total</th>
              <th className="py-2 pr-3">PII Redacted</th>
              <th className="py-2 pr-3">Status</th>
              <th className="py-2">Date</th>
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
      </Card>
    </div>
  );
};
