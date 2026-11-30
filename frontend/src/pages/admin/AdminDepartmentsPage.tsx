import React, { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useLang } from "../../context/LangContext";
import { Card, ErrorState, PageHeader, SkeletonBlock } from "../../components/UI";

interface DeptItem {
  id: number;
  name: string;
  code: string;
  complaints: number;
  officials: number;
}

export const AdminDepartmentsPage: React.FC = () => {
  const { bi } = useLang();
  const [items, setItems] = useState<DeptItem[]>([]);
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.get<DeptItem[]>("/admin/departments");
      setItems(res.data);
    } catch {
      setError("Failed to load departments.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const addDept = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/admin/departments", { name, code });
      setName("");
      setCode("");
      void load();
    } catch {
      setError("Unable to create department.");
    }
  };

  return (
    <div>
      <PageHeader
        title={bi("Department Management", "विभाग प्रबंधन")}
        description={bi(
          "Register departments, monitor assigned officials, and inspect departmental record volume.",
          "विभाग पंजीकृत करें, नियुक्त अधिकारियों की निगरानी करें और विभागीय रिकॉर्ड देखें।"
        )}
      />
      <Card title="Add Department" className="mb-6">
        <form onSubmit={(e) => void addDept(e)} className="flex flex-wrap gap-3">
          <input
            type="text"
            required
            placeholder="Department Name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="w-64 rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
          />
          <input
            type="text"
            required
            placeholder="Code (e.g. PWD)"
            value={code}
            onChange={(e) => setCode(e.target.value)}
            className="w-36 rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
          />
          <button type="submit" className="rounded-lg bg-emerald-600 px-4 py-1.5 text-xs font-semibold text-white">
            Add Department
          </button>
        </form>
      </Card>
      {error && <ErrorState message={error} />}
      {loading && <SkeletonBlock rows={4} />}
      {!loading && (
        <Card>
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2 pr-3">Code</th>
                <th className="py-2 pr-3">Department Name</th>
                <th className="py-2 pr-3">Officials Assigned</th>
                <th className="py-2">Complaints in Platform</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.map((d) => (
                <tr key={d.id}>
                  <td className="py-2 pr-3 font-bold">{d.code}</td>
                  <td className="py-2 pr-3 font-medium">{d.name}</td>
                  <td className="py-2 pr-3">{d.officials}</td>
                  <td className="py-2">{d.complaints}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
};
