import React, { useCallback, useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useLang } from "../../context/LangContext";
import { Card, ErrorState, PageHeader, SkeletonBlock } from "../../components/UI";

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
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setError(null);
    api
      .get<DataQuality>("/analyst/data-quality")
      .then((res) => setData(res.data))
      .catch(() => setError(bi("Unable to load data quality diagnostics.", "डेटा गुणवत्ता जांच लोड करने में असमर्थ।")));
  }, [bi]);

  useEffect(() => {
    load();
  }, [load]);

  if (error) return <ErrorState message={error} onRetry={load} />;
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
          { label: bi("Total Records", "कुल रिकॉर्ड"), value: data.total_records },
          { label: bi("Completeness Score", "पूर्णता स्कोर"), value: `${data.completeness_score}%` },
          { label: bi("Exact Duplicate Filings", "समान डुप्लिकेट शिकायतें"), value: data.exact_duplicate_filings },
          { label: bi("Missing Closure Remarks", "अनुपस्थित निराकरण टिप्पणी"), value: data.missing_closure_remarks },
          { label: bi("Missing Resolution Dates", "अनुपस्थित समाधान तिथि"), value: data.missing_closed_at },
          { label: bi("Invalid Schema Records", "अमान्य स्कीमा रिकॉर्ड"), value: data.invalid_records },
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
