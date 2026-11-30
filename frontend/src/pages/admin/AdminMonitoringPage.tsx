import React, { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useLang } from "../../context/LangContext";
import { Badge, Card, PageHeader, SkeletonBlock } from "../../components/UI";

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

  useEffect(() => {
    api.get<HealthData>("/admin/system-health").then((res) => setData(res.data));
  }, []);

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
        <Card title="API & Database">
          <div className="space-y-2 text-xs">
            <div className="flex justify-between">
              <span>API Health</span>
              <Badge variant="emerald">{data.api_status}</Badge>
            </div>
            <div className="flex justify-between">
              <span>Database Connectivity</span>
              <Badge variant="emerald">{data.database_status}</Badge>
            </div>
            <div className="flex justify-between">
              <span>Complaints in Database</span>
              <strong>{data.records_in_db}</strong>
            </div>
          </div>
        </Card>
        <Card title="Background & Security">
          <div className="space-y-2 text-xs">
            <div className="flex justify-between">
              <span>Background Jobs</span>
              <strong>{data.background_jobs}</strong>
            </div>
            <div className="flex justify-between">
              <span>HTTP Security Middleware</span>
              <Badge variant="emerald">{data.security_headers}</Badge>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
};
