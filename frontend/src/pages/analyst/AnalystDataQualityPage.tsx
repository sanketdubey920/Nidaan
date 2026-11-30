import React, { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useLang } from "../../context/LangContext";
import { Card, PageHeader, SkeletonBlock } from "../../components/UI";

interface DataQuality {
  total_records: number;
  completeness_score: number;
  missing_closed_at: number;
  missing_closure_remarks: number;
  exact_duplicate_filings: number;
  invalid_records: number;
}

export const AnalystDataQualityPage: React.FC = () => {
  const { bi } = useLang();
  const [data, setData] = useState<DataQuality | null>(null);

  useEffect(() => {
    api.get<DataQuality>("/analyst/data-quality").then((res) => setData(res.data));
  }, []);

  if (!data) return <SkeletonBlock rows={4} />;

  return (
    <div>
      <PageHeader
        title={bi("Data Quality & Completeness Diagnostics", "डेटा गुणवत्ता एवं पूर्णता जांच")}
        description={bi(
          "Audit missing values, duplicate filings, and schema completeness before clustering and root-cause modelling.",
          "क्लस्टरिंग और मूल-कारण मॉडलिंग से पहले अनुपस्थित मान, डुप्लिकेट प्रविष्टियां और स्कीमा पूर्णता की जांच करें।"
        )}
      />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {[
          { label: "Total Records", value: data.total_records },
          { label: "Completeness Score", value: `${data.completeness_score}%` },
          { label: "Exact Duplicate Filings", value: data.exact_duplicate_filings },
          { label: "Missing Closure Remarks", value: data.missing_closure_remarks },
          { label: "Missing Resolution Dates", value: data.missing_closed_at },
          { label: "Invalid Schema Records", value: data.invalid_records },
        ].map((m) => (
          <Card key={m.label}>
            <div className="text-xs font-medium text-slate-500">{m.label}</div>
            <div className="mt-1 text-2xl font-bold text-slate-900">{m.value}</div>
          </Card>
        ))}
      </div>
    </div>
  );
};
