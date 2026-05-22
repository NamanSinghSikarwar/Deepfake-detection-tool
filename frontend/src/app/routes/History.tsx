import { useState, useEffect } from "react";
import { Search, Filter, LayoutDashboard, Clock, ShieldAlert, Settings, FileText } from "lucide-react";
import { Link } from "react-router";
import { clsx } from "clsx";

// ── Types ──────────────────────────────────────────────────────────
interface ScanRecord {
  id: string;
  filename: string;
  status: string;
  result: string;
  confidence_score: number;
  timestamp: string;
}

export function History() {
  const [records, setRecords]       = useState<ScanRecord[]>([]);
  const [loading, setLoading]       = useState(true);
  const [error, setError]           = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [filterStatus, setFilterStatus] = useState<"All" | "Verified" | "Flagged">("All");

  // ── Fetch from Flask on mount ────────────────────────────────────
  useEffect(() => {
    fetch("http://127.0.0.1:5000/api/history?limit=100")
      .then((res) => {
        if (!res.ok) throw new Error("Server error");
        return res.json();
      })
      .then((data) => {
        setRecords(data.records || []);
        setLoading(false);
      })
      .catch(() => {
        setError("Cannot reach Flask backend on port 5000.");
        setLoading(false);
      });
  }, []);

  // ── Derived values ───────────────────────────────────────────────
  const totalScanned  = records.length;
  const totalFlagged  = records.filter((r) => r.result === "AI-Generated").length;
  const totalVerified = records.filter((r) => r.result === "Real").length;

  // Map backend fields to display values
  const mapped = records.map((r) => ({
    ...r,
    displayStatus: r.result === "AI-Generated" ? "Flagged" : "Verified",
    displayDate:   r.timestamp?.replace("T", " ").slice(0, 16) ?? "",
  }));

  // Filter + search
  const filtered = mapped
    .filter((r) => filterStatus === "All" || r.displayStatus === filterStatus)
    .filter((r) => r.filename.toLowerCase().includes(searchQuery.toLowerCase()));

  return (
    <div className="flex-1 flex gap-8 w-full max-w-6xl mx-auto pt-4">

      {/* ── Sidebar ───────────────────────────────────────────────── */}
      <aside className="w-56 shrink-0 flex flex-col gap-2">
        <div className="mb-4 px-3">
          <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Dashboard</h2>
        </div>
        <SidebarLink icon={<LayoutDashboard size={18} />} label="Overview"      isActive />
        <SidebarLink icon={<Clock size={18} />}          label="Recent Scans"  />
        <SidebarLink icon={<ShieldAlert size={18} />}    label="Flagged Media" />
        <div className="mt-8 mb-4 px-3">
          <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Settings</h2>
        </div>
        <SidebarLink icon={<FileText size={18} />}  label="API Logs"     />
        <SidebarLink icon={<Settings size={18} />}  label="Preferences"  />
      </aside>

      {/* ── Main content ─────────────────────────────────────────── */}
      <div className="flex-1 flex flex-col min-w-0 space-y-8">

        {/* KPI cards — live counts from Flask */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <KpiCard label="Total Images Scanned"    value={loading ? "—" : totalScanned.toLocaleString()} />
          <KpiCard label="Flagged Manipulations"   value={loading ? "—" : totalFlagged.toLocaleString()} isAlert />
          <KpiCard label="Verified Authentic"      value={loading ? "—" : totalVerified.toLocaleString()} />
        </div>

        {/* Error banner */}
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 text-sm px-4 py-3 rounded-lg">
            ⚠ {error} — Start Flask with <code className="font-mono">python app.py</code>
          </div>
        )}

        {/* Table */}
        <div className="bg-white border border-slate-200 rounded-xl shadow-[0_4px_20px_rgba(0,0,0,0.03)] flex flex-col overflow-hidden">

          {/* Filters */}
          <div className="p-4 border-b border-slate-200 flex flex-wrap items-center justify-between gap-4 bg-slate-50/50">
            <div className="relative w-full max-w-sm">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
              <input
                type="text"
                placeholder="Search file names..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-9 pr-4 py-2 text-sm bg-white border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 transition-shadow"
              />
            </div>
            <div className="flex gap-2">
              {(["All", "Verified", "Flagged"] as const).map((f) => (
                <button
                  key={f}
                  onClick={() => setFilterStatus(f)}
                  className={clsx(
                    "flex items-center gap-2 px-3 py-2 text-sm font-medium rounded-lg border transition-colors",
                    filterStatus === f
                      ? "bg-blue-600 text-white border-blue-600"
                      : "bg-white text-slate-700 border-slate-300 hover:bg-slate-50"
                  )}
                >
                  <Filter className="w-3 h-3" />
                  {f}
                </button>
              ))}
            </div>
          </div>

          {/* Table body */}
          <div className="overflow-x-auto">
            {loading ? (
              <div className="py-16 text-center text-slate-400 text-sm">
                Loading scans from Flask…
              </div>
            ) : filtered.length === 0 ? (
              <div className="py-16 text-center text-slate-400 text-sm">
                {records.length === 0
                  ? "No scans yet. Upload an image to get started."
                  : "No records match your search."}
              </div>
            ) : (
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="bg-slate-50 text-xs uppercase tracking-wider text-slate-500 border-b border-slate-200">
                    <th className="px-6 py-4 font-medium">File Name</th>
                    <th className="px-6 py-4 font-medium">Timestamp</th>
                    <th className="px-6 py-4 font-medium">Confidence</th>
                    <th className="px-6 py-4 font-medium">Status</th>
                    <th className="px-6 py-4 font-medium text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {filtered.map((row) => (
                    <tr key={row.id} className="hover:bg-slate-50/50 transition-colors">
                      <td className="px-6 py-3">
                        <span className="text-sm font-bold text-slate-900">{row.filename}</span>
                        <p className="text-[10px] text-slate-400 font-mono">{row.id.slice(0, 8)}</p>
                      </td>
                      <td className="px-6 py-3">
                        <span className="font-mono text-xs text-slate-500">{row.displayDate}</span>
                      </td>
                      <td className="px-6 py-3">
                        <span className={clsx(
                          "font-mono text-sm font-semibold",
                          row.displayStatus === "Verified" ? "text-emerald-600" : "text-red-600"
                        )}>
                          {row.confidence_score?.toFixed(1)}%
                        </span>
                      </td>
                      <td className="px-6 py-3">
                        <span className={clsx(
                          "inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium border",
                          row.displayStatus === "Verified"
                            ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                            : "bg-red-50 text-red-700 border-red-200"
                        )}>
                          {row.displayStatus}
                        </span>
                      </td>
                      <td className="px-6 py-3 text-right">
                        <Link
                          to="/report"
                          state={{ result: row }}
                          className="text-sm text-blue-600 hover:text-blue-800 hover:underline font-medium"
                        >
                          Open Report
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>

        <p className="text-right text-xs text-slate-400 font-mono">
          {filtered.length} record{filtered.length !== 1 ? "s" : ""} shown
        </p>
      </div>
    </div>
  );
}

function SidebarLink({ icon, label, isActive = false }: { icon: React.ReactNode; label: string; isActive?: boolean }) {
  return (
    <button className={clsx(
      "w-full flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors text-left",
      isActive ? "bg-blue-50 text-blue-600" : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
    )}>
      {icon}
      {label}
    </button>
  );
}

function KpiCard({ label, value, isAlert = false }: { label: string; value: string; isAlert?: boolean }) {
  return (
    <div className="bg-white border border-slate-200 p-5 rounded-xl shadow-sm flex flex-col justify-center">
      <p className="text-sm text-slate-500 font-medium mb-1">{label}</p>
      <p className={clsx(
        "text-3xl font-bold font-mono tracking-tight",
        isAlert ? "text-red-600" : "text-slate-900"
      )}>
        {value}
      </p>
    </div>
  );
}