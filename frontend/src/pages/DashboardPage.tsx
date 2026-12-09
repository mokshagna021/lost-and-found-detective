import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  FileSearch,
  PackageCheck,
  Sparkles,
  CheckCircle2,
  ShieldAlert,
  TrendingUp,
  PlusCircle,
  SearchCode,
  Bell,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { StatusBadge } from '../components/StatusBadge';

const PIE_COLORS = ['#3B82F6', '#06B6D4', '#22C55E', '#F59E0B', '#8B5CF6', '#EC4899'];

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get('/admin/dashboard-summary')
      .then((res) => setData(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-24 rounded-2xl bg-slate-200 dark:bg-[#172554]/40" />
        <div className="grid sm:grid-cols-3 lg:grid-cols-6 gap-4">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-28 rounded-2xl bg-slate-200 dark:bg-[#172554]/40" />
          ))}
        </div>
      </div>
    );
  }

  const kpis = data?.kpis || {};
  const prov = data?.data_provenance || {};

  const statCards = [
    { label: 'Total Lost Items', value: kpis.total_lost ?? 0, icon: FileSearch, color: 'text-[#3B82F6]' },
    { label: 'Total Found Items', value: kpis.total_found ?? 0, icon: PackageCheck, color: 'text-[#06B6D4]' },
    { label: 'Potential Matches', value: kpis.potential_matches ?? 0, icon: Sparkles, color: 'text-indigo-400' },
    { label: 'Recovered Items', value: kpis.recovered_items ?? 0, icon: CheckCircle2, color: 'text-[#22C55E]' },
    { label: 'Pending Verification', value: kpis.pending_verification ?? 0, icon: ShieldAlert, color: 'text-[#F59E0B]' },
    { label: 'Recovery Rate', value: `${kpis.recovery_success_rate ?? 0}%`, icon: TrendingUp, color: 'text-[#06B6D4]' },
  ];

  return (
    <div className="space-y-6">
      {/* Header & Quick Actions */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold">Detective Command Center</h1>
          <p className="text-sm text-slate-600 dark:text-slate-300 mt-0.5">
            Dataset overview: {prov.live_records ?? 0} live submissions &bull; {prov.demo_records ?? 0} clearly-labelled demo cases
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          {(user?.role === 'student' || user?.role === 'admin') && (
            <Link
              to="/report-lost"
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-[#3B82F6] to-[#06B6D4] text-white text-xs font-semibold shadow-md shadow-blue-500/20"
            >
              <PlusCircle className="w-4 h-4" /> Report Lost Item
            </Link>
          )}
          {(user?.role === 'finder' || user?.role === 'admin') && (
            <Link
              to="/report-found"
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#22C55E] text-white text-xs font-semibold shadow-md shadow-emerald-500/20"
            >
              <PackageCheck className="w-4 h-4" /> Report Found Item
            </Link>
          )}
          <Link
            to="/investigation"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-slate-300 dark:border-blue-500/30 text-xs font-semibold hover:bg-white/60 dark:hover:bg-[#172554]/60"
          >
            <SearchCode className="w-4 h-4 text-[#06B6D4]" /> AI Investigation
          </Link>
        </div>
      </div>

      {/* 6 KPI Stat Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
        {statCards.map((c) => {
          const Icon = c.icon;
          return (
            <div key={c.label} className="glass-card rounded-2xl p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500 dark:text-slate-400">{c.label}</span>
                <Icon className={`w-4 h-4 ${c.color}`} />
              </div>
              <div className="font-display text-2xl font-bold mt-2">{c.value}</div>
            </div>
          );
        })}
      </div>

      {/* Charts */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 glass-card rounded-2xl p-5">
          <h2 className="font-semibold text-base mb-4">Recovery &amp; Reporting Activity</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data?.recovery_activity || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Area type="monotone" dataKey="lost" stroke="#3B82F6" fill="#3B82F6" fillOpacity={0.2} name="Lost" />
                <Area type="monotone" dataKey="found" stroke="#06B6D4" fill="#06B6D4" fillOpacity={0.2} name="Found" />
                <Area type="monotone" dataKey="recovered" stroke="#22C55E" fill="#22C55E" fillOpacity={0.25} name="Recovered" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-5 glass-card rounded-2xl p-5">
          <h2 className="font-semibold text-base mb-4">Item Category Distribution</h2>
          <div className="h-64 flex items-center">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data?.category_distribution || []}
                  dataKey="count"
                  nameKey="category"
                  cx="50%"
                  cy="50%"
                  innerRadius={52}
                  outerRadius={82}
                  paddingAngle={3}
                >
                  {(data?.category_distribution || []).map((_: any, i: number) => (
                    <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* High-confidence matches + Notifications */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 glass-card rounded-2xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-base">Top AI-Discovered Matches</h2>
            <Link to="/matches" className="text-xs font-semibold text-[#3B82F6] hover:underline">
              View All
            </Link>
          </div>
          {(data?.high_confidence_matches || []).map((m: any) => (
            <div
              key={m.match_id}
              className="p-3.5 rounded-xl bg-slate-50 dark:bg-[#172554]/50 border border-slate-200 dark:border-blue-500/20 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
            >
              <div>
                <div className="font-semibold text-sm">
                  {m.lost_item_name} <span className="text-slate-400">↔</span> {m.found_item_name}
                </div>
                <div className="text-xs text-slate-500 dark:text-slate-400">
                  {m.match_id} &bull; {m.category}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className="font-mono text-sm font-bold text-[#06B6D4]">{m.overall_score}%</span>
                <StatusBadge value={m.confidence_band} />
              </div>
            </div>
          ))}
        </div>

        <div className="lg:col-span-5 glass-card rounded-2xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-base flex items-center gap-2">
              <Bell className="w-4 h-4 text-[#06B6D4]" /> Recent Notifications
            </h2>
            <Link to="/notifications" className="text-xs font-semibold text-[#3B82F6] hover:underline">
              Inbox
            </Link>
          </div>
          {(data?.recent_notifications || []).length === 0 ? (
            <p className="text-sm text-slate-500 dark:text-slate-400 py-6 text-center">No notifications yet.</p>
          ) : (
            (data?.recent_notifications || []).map((n: any) => (
              <div
                key={n.notification_id}
                className="p-3 rounded-xl bg-slate-50 dark:bg-[#172554]/50 border border-slate-200 dark:border-blue-500/20 text-xs"
              >
                <div className="font-semibold text-[#06B6D4]">{n.notification_type}</div>
                <div className="text-slate-700 dark:text-slate-200 mt-0.5">{n.message}</div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Recently Reported Lost & Found */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="glass-card rounded-2xl p-5 space-y-3">
          <h2 className="font-semibold text-base">Recently Reported Lost Items</h2>
          {(data?.recent_lost || []).map((item: any) => (
            <Link
              key={item.lost_item_id}
              to={`/investigation/${item.lost_item_id}`}
              className="flex items-center justify-between p-3 rounded-xl bg-slate-50 dark:bg-[#172554]/40 hover:border-[#3B82F6]/40 border border-slate-200 dark:border-blue-500/20 transition"
            >
              <div>
                <div className="font-semibold text-sm">{item.item_name}</div>
                <div className="text-xs text-slate-500 dark:text-slate-400">
                  {item.location} &bull; {item.lost_date}
                </div>
              </div>
              <StatusBadge value={item.status} />
            </Link>
          ))}
        </div>

        <div className="glass-card rounded-2xl p-5 space-y-3">
          <h2 className="font-semibold text-base">Recently Reported Found Items</h2>
          {(data?.recent_found || []).map((item: any) => (
            <Link
              key={item.found_item_id}
              to={`/investigation/${item.found_item_id}`}
              className="flex items-center justify-between p-3 rounded-xl bg-slate-50 dark:bg-[#172554]/40 hover:border-[#06B6D4]/40 border border-slate-200 dark:border-blue-500/20 transition"
            >
              <div>
                <div className="font-semibold text-sm">{item.item_name}</div>
                <div className="text-xs text-slate-500 dark:text-slate-400">
                  {item.location} &bull; {item.found_date}
                </div>
              </div>
              <StatusBadge value={item.status} />
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
};
