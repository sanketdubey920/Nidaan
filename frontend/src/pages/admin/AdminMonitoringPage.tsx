import React, { useCallback, useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useLang } from "../../context/LangContext";
import { Badge, Card, ErrorState, PageHeader, SkeletonBlock } from "../../components/UI";

interface HealthData {
  api_status: string;
  database_status: string;
  records_in_db: number;
  background_jobs: string;
  security_headers: string;
}

export const AdminMonitoringPage: React.FC = () => {
  const { bi } = useLang();
  const [data, setData] = useState<HealthData | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setError(null);
    api
      .get<HealthData>("/admin/system-health")
      .then((res) => setData(res.data))
      .catch(() => setError(bi("Unable to fetch system health telemetry.", "सिस्टम स्वास्थ्य स्थिति लोड करने में असमर्थ।")));
  }, [bi]);

  useEffect(() => {
    load();
  }, [load]);

  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!data) return <SkeletonBlock rows={3} />;

  return (
    <div>
      <PageHeader
        title={bi("System Monitoring", "सिस्टम निगरानी")}
        description={bi(
          "Live API, database, background processing, and security posture status.",
          "लाइव एपीआई, डेटाबेस, बैकग्राउंड प्रोसेसिंग और सुरक्षा स्थिति।"
        )}
      />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Card title={bi("API & Database", "एपीआई एवं डेटाबेस")}>
          <div className="space-y-2 text-xs">
            <div className="flex justify-between">
              <span>{bi("API Health", "एपीआई स्वास्थ्य")}</span>
              <Badge variant="emerald">{data.api_status}</Badge>
            </div>
            <div className="flex justify-between">
              <span>{bi("Database Connectivity", "डेटाबेस कनेक्टिविटी")}</span>
              <Badge variant="emerald">{data.database_status}</Badge>
            </div>
            <div className="flex justify-between">
              <span>{bi("Complaints in Database", "डेटाबेस में शिकायतें")}</span>
              <strong>{data.records_in_db}</strong>
            </div>
          </div>
        </Card>
        <Card title={bi("Background & Security", "बैकग्राउंड एवं सुरक्षा")}>
          <div className="space-y-2 text-xs">
            <div className="flex justify-between">
              <span>{bi("Background Jobs", "बैकग्राउंड कार्य")}</span>
              <strong>{data.background_jobs}</strong>
            </div>
            <div className="flex justify-between">
              <span>{bi("HTTP Security Middleware", "HTTP सुरक्षा मिडलवेयर")}</span>
              <Badge variant="emerald">{data.security_headers}</Badge>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
};
