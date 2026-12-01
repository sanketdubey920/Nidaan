import React, { useEffect, useRef, useState } from "react";
import L from "leaflet";
import { api } from "../lib/api";
import { useLang } from "../context/LangContext";
import { Badge, Card, ErrorState, PageHeader, SkeletonBlock } from "../components/UI";

interface DistrictGeo {
  district: string;
  latitude: number | null;
  longitude: number | null;
  population: number;
  is_synthetic: boolean;
  complaint_count: number;
  repeat_count: number;
}

interface HotspotItem {
  ward: string;
  district: string;
  department: string;
  service_category: string;
  complaint_count: number;
  boomerang_count: number;
  priority_score: number;
}

export const GeographicPage: React.FC = () => {
  const { bi } = useLang();
  const [districts, setDistricts] = useState<DistrictGeo[]>([]);
  const [hotspots, setHotspots] = useState<HotspotItem[]>([]);
  const [selected, setSelected] = useState<DistrictGeo | null>(null);
  const [department, setDepartment] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const mapRef = useRef<HTMLDivElement | null>(null);
  const leafletRef = useRef<L.Map | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const [dRes, hRes] = await Promise.all([
        api.get<DistrictGeo[]>("/geographic/districts", {
          params: { department: department || undefined },
        }),
        api.get<HotspotItem[]>("/geographic/hotspots"),
      ]);
      setDistricts(dRes.data);
      setHotspots(hRes.data);
      if (dRes.data.length > 0 && !selected) {
        setSelected(dRes.data[0]);
      }
    } catch {
      setError("Failed to load geographic intelligence data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [department]);

  useEffect(() => {
    if (!mapRef.current || loading || districts.length === 0) return;
    if (leafletRef.current) {
      leafletRef.current.remove();
      leafletRef.current = null;
    }
    const map = L.map(mapRef.current).setView([23.8, 78.2], 6);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
    }).addTo(map);

    districts.forEach((d) => {
      if (d.latitude === null || d.longitude === null) return;
      const circle = L.circleMarker([d.latitude, d.longitude], {
        radius: Math.max(10, Math.min(26, d.complaint_count / 10)),
        color: "#059669",
        fillColor: "#10b981",
        fillOpacity: 0.55,
      }).addTo(map);
      circle.bindTooltip(`${d.district}: ${d.complaint_count} complaints`);
      circle.on("click", () => setSelected(d));
    });

    leafletRef.current = map;
    return () => {
      map.remove();
      leafletRef.current = null;
    };
  }, [districts, loading]);

  return (
    <div>
      <PageHeader
        title={bi("Geographic Intelligence (Madhya Pradesh Synthetic Regions)", "भौगोलिक बुद्धिमत्ता (मध्य प्रदेश कृत्रिम क्षेत्र)")}
        description={bi(
          "Interactive Leaflet map paired with an accessible district & ward hotspot data table.",
          "सुलभ जिला एवं वार्ड हॉटस्पॉट डेटा तालिका के साथ इंटरैक्टिव लीफलेट मानचित्र।"
        )}
        actions={
          <select
            aria-label="Filter map by department"
            value={department}
            onChange={(e) => setDepartment(e.target.value)}
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium"
          >
            <option value="">All Departments</option>
            <option value="Public Health Engineering">Public Health Engineering</option>
            <option value="Energy">Energy</option>
            <option value="Urban Administration">Urban Administration</option>
          </select>
        }
      />

      {error && <ErrorState message={error} onRetry={() => void load()} />}
      {loading && <SkeletonBlock rows={6} />}

      {!loading && (
        <>
          <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-3">
            <Card title="Interactive District Map" className="lg:col-span-2">
              <div
                role="group"
                aria-label={bi("Keyboard district selector", "कीबोर्ड जिला चयनकर्ता")}
                className="mb-3 flex flex-wrap gap-1.5"
              >
                {districts.map((d) => {
                  const isActive = selected?.district === d.district;
                  return (
                    <button
                      key={d.district}
                      type="button"
                      aria-pressed={isActive}
                      onClick={() => {
                        setSelected(d);
                        if (d.latitude !== null && d.longitude !== null) {
                          leafletRef.current?.setView([d.latitude, d.longitude], 8);
                        }
                      }}
                      className={`min-h-7 rounded-md border px-2.5 py-1 text-xs font-semibold transition-colors ${
                        isActive
                          ? "border-emerald-700 bg-emerald-700 text-white"
                          : "border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
                      }`}
                    >
                      {d.district} ({d.complaint_count})
                    </button>
                  );
                })}
              </div>
              <div ref={mapRef} className="h-80 w-full rounded-lg border border-slate-200" aria-label="Madhya Pradesh synthetic district map" />
            </Card>

            <Card title="Selected District Panel">
              {selected ? (
                <div className="space-y-3 text-xs">
                  <div className="text-base font-bold text-slate-900">{selected.district}</div>
                  <Badge variant="amber">Synthetic Demo Region</Badge>
                  <dl className="grid grid-cols-2 gap-2 pt-2">
                    <div>
                      <dt className="text-slate-500">Complaints</dt>
                      <dd className="text-lg font-bold text-slate-900">{selected.complaint_count}</dd>
                    </div>
                    <div>
                      <dt className="text-slate-500">Repeat Signals</dt>
                      <dd className="text-lg font-bold text-emerald-700">{selected.repeat_count}</dd>
                    </div>
                    <div>
                      <dt className="text-slate-500">Population</dt>
                      <dd className="font-semibold">{selected.population.toLocaleString()}</dd>
                    </div>
                    <div>
                      <dt className="text-slate-500">Coordinates</dt>
                      <dd className="font-semibold">
                        {selected.latitude?.toFixed(2)}, {selected.longitude?.toFixed(2)}
                      </dd>
                    </div>
                  </dl>
                </div>
              ) : (
                <p className="text-xs text-slate-500">Click a district marker on the map.</p>
              )}
            </Card>
          </div>

          <Card title="Accessible District & Ward Hotspot Table (Map Alternative)">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500">
                    <th scope="col" className="py-2 pr-3">Ward</th>
                    <th scope="col" className="py-2 pr-3">District</th>
                    <th scope="col" className="py-2 pr-3">Department</th>
                    <th scope="col" className="py-2 pr-3">Service</th>
                    <th scope="col" className="py-2 pr-3">Cluster Complaints</th>
                    <th scope="col" className="py-2 pr-3">Boomerangs</th>
                    <th scope="col" className="py-2">Priority Score</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {hotspots.map((h) => (
                    <tr key={`${h.ward}-${h.service_category}-${h.priority_score}`}>
                      <td className="py-2 pr-3 font-semibold">{h.ward}</td>
                      <td className="py-2 pr-3">{h.district}</td>
                      <td className="py-2 pr-3">{h.department}</td>
                      <td className="py-2 pr-3">{h.service_category}</td>
                      <td className="py-2 pr-3">{h.complaint_count}</td>
                      <td className="py-2 pr-3">{h.boomerang_count}</td>
                      <td className="py-2 font-bold text-emerald-700">{h.priority_score}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
    </div>
  );
};
