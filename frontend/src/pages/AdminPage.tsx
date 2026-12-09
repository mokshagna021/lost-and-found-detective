import React, { useEffect, useState } from 'react';
import {
  SlidersHorizontal,
  Download,
  Users,
  Activity,
  ShieldAlert,
  FileWarning,
  Cpu,
  CheckCircle2,
  Ban,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';
import { StatusBadge } from '../components/StatusBadge';

type AdminTab = 'analytics' | 'users' | 'reports' | 'disputes' | 'logs';

export const AdminPage: React.FC = () => {
  const { pushToast } = useToast();
  const [tab, setTab] = useState<AdminTab>('analytics');
  const [analytics, setAnalytics] = useState<any>(null);
  const [users, setUsers] = useState<any[]>([]);
  const [lost, setLost] = useState<any[]>([]);
  const [found, setFound] = useState<any[]>([]);
  const [duplicates, setDuplicates] = useState<any[]>([]);
  const [flags, setFlags] = useState<any[]>([]);
  const [recoveries, setRecoveries] = useState<any[]>([]);
  const [logs, setLogs] = useState<any[]>([]);
  const [logTotal, setLogTotal] = useState(0);
  const [logPage, setLogPage] = useState(1);
  const [agentFilter, setAgentFilter] = useState('All');
  const [weights, setWeights] = useState<Record<string, number>>({
    visual_similarity: 30,
    description_similarity: 25,
    distinguishing_features: 20,
    location_compatibility: 10,
    time_compatibility: 10,
    category_compatibility: 5,
  });

  const loadTabData = async () => {
    try {
      const [anRes, uRes, lRes, fRes, dRes, flRes, recRes, wRes] = await Promise.all([
        api.get('/admin/analytics'),
        api.get('/admin/users'),
        api.get('/lost-items'),
        api.get('/found-items'),
        api.get('/admin/duplicates'),
        api.get('/admin/flags'),
        api.get('/recovery'),
        api.get('/admin/matching-weights'),
      ]);
      setAnalytics(anRes.data);
      setUsers(uRes.data.users || []);
      setLost(lRes.data.items || []);
      setFound(fRes.data.items || []);
      setDuplicates(dRes.data.duplicates || []);
      setFlags(flRes.data.flags || []);
      setRecoveries(recRes.data.recoveries || []);
      if (wRes.data?.weights) setWeights(wRes.data.weights);
    } catch {
      pushToast('Failed to load admin control data.', 'error');
    }
  };

  const loadLogs = async (p = logPage, ag = agentFilter) => {
    try {
      const res = await api.get('/admin/agent-logs', {
        params: { page: p, page_size: 12, agent_name: ag },
      });
      setLogs(res.data.logs || []);
      setLogTotal(res.data.total || 0);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadTabData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    loadLogs(logPage, agentFilter);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [logPage, agentFilter]);

  const toggleUserStatus = async (userId: string, current: string) => {
    const next = current === 'active' ? 'suspended' : 'active';
    await api.patch(`/admin/users/${userId}`, { account_status: next });
    pushToast(`User ${userId} is now ${next}.`, 'info');
    loadTabData();
  };

  const moderateFlag = async (flagId: string, action: 'dismiss' | 'close_report') => {
    await api.post(`/admin/flags/${flagId}/moderate`, { action, notes: `Moderated by admin (${action})` });
    pushToast(`Flag ${flagId} resolved (${action}).`, 'success');
    loadTabData();
  };

  const resolveDispute = async (recoveryId: string, newStatus: 'RECOVERED' | 'REJECTED_MATCH') => {
    await api.post(`/recovery/${recoveryId}/resolve`, {
      resolution: `Administrator resolved dispute as ${newStatus}`,
      new_recovery_status: newStatus,
    });
    pushToast(`Dispute ${recoveryId} resolved.`, 'success');
    loadTabData();
  };

  const handleExport = async () => {
    const res = await api.get('/admin/export');
    const blob = new Blob([JSON.stringify(res.data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `lost-found-detective-export-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
    pushToast('Platform report exported cleanly (private fields redacted).', 'success');
  };

  const handleExportCsv = async () => {
    const res = await api.get('/admin/export-csv', { responseType: 'blob' });
    const url = URL.createObjectURL(res.data);
    const a = document.createElement('a');
    a.href = url;
    a.download = `lost-found-detective-report-${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    pushToast('CSV report downloaded.', 'success');
  };

  const saveWeights = async () => {
    try {
      const res = await api.put('/admin/matching-weights', weights);
      setWeights(res.data.weights);
      pushToast('Smart Matching Agent heuristic weights updated (normalized to 100%).', 'success');
    } catch {
      pushToast('Failed to update matching weights.', 'error');
    }
  };

  const metrics = analytics?.metrics || {};
  const health = analytics?.system_health || {};

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold flex items-center gap-2">
            <SlidersHorizontal className="w-7 h-7 text-[#06B6D4]" /> Administrator Control Center
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-300 mt-0.5">
            Monitor AI matching, resolve high-risk verifications &amp; disputes, inspect agent logs, and audit system health.
          </p>
        </div>
        <div className="flex flex-wrap gap-2 self-start">
          <button
            onClick={handleExportCsv}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-slate-300 dark:border-blue-500/30 text-xs font-semibold"
          >
            <Download className="w-4 h-4" /> Export CSV
          </button>
          <button
            onClick={handleExport}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-[#3B82F6] to-[#06B6D4] text-white text-xs font-semibold"
          >
            <Download className="w-4 h-4" /> Export Audit JSON
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2">
        {(
          [
            ['analytics', 'Analytics & Health', Activity],
            ['users', 'Users', Users],
            ['reports', 'Reports & Duplicates', FileWarning],
            ['disputes', 'Disputes & Flags', ShieldAlert],
            ['logs', 'Agent Activity Logs', Cpu],
          ] as const
        ).map(([key, label, Icon]) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold transition ${
              tab === key ? 'bg-[#3B82F6] text-white' : 'glass-card text-slate-600 dark:text-slate-300'
            }`}
          >
            <Icon className="w-4 h-4" /> {label}
          </button>
        ))}
      </div>

      {tab === 'analytics' && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              ['Total Reports', metrics.total_reports ?? 0],
              ['Lost-to-Found Match Rate', `${metrics.lost_to_found_matching_rate ?? 0}%`],
              ['Successful Recovery Rate', `${metrics.successful_recovery_rate ?? 0}%`],
              ['Avg Recovery Time', `${metrics.avg_recovery_hours ?? 0} hrs`],
            ].map(([lbl, val]) => (
              <div key={String(lbl)} className="glass-card rounded-2xl p-5">
                <div className="text-xs text-slate-500">{lbl}</div>
                <div className="font-display text-2xl font-bold mt-1 text-[#06B6D4]">{val}</div>
                <div className="text-[11px] text-slate-400 mt-1">
                  {metrics.live_records ?? 0} live / {metrics.demo_records ?? 0} demo
                </div>
              </div>
            ))}
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            <div className="glass-card rounded-2xl p-5">
              <h3 className="font-semibold text-sm mb-3">Frequently Reported Campus Locations</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analytics?.hot_locations || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                    <XAxis dataKey="location" tick={{ fontSize: 10 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#3B82F6" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="glass-card rounded-2xl p-5 space-y-4">
              <h3 className="font-semibold text-sm">System Health &amp; Multi-Agent Processing</h3>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30">
                  <div className="text-slate-400">API Status</div>
                  <div className="font-bold text-[#22C55E] uppercase mt-0.5">{health.api_status || 'healthy'}</div>
                </div>
                <div className="p-3 rounded-xl bg-blue-500/10 border border-blue-500/30">
                  <div className="text-slate-400">Database Backend</div>
                  <div className="font-bold uppercase mt-0.5">{health.database_backend || 'sqlite'}</div>
                </div>
                <div className="p-3 rounded-xl bg-cyan-500/10 border border-cyan-500/30">
                  <div className="text-slate-400">AI Engine Mode</div>
                  <div className="font-bold mt-0.5">{health.ai_mode || 'demo_heuristic'}</div>
                </div>
                <div className="p-3 rounded-xl bg-slate-100 dark:bg-[#172554]/50">
                  <div className="text-slate-400">Total Agent Executions</div>
                  <div className="font-mono font-bold mt-0.5">{health.total_agent_runs || 0}</div>
                </div>
              </div>
              <div className="space-y-1.5 text-xs">
                {(analytics?.agent_stats || []).map((a: any) => (
                  <div key={a.agent} className="flex justify-between py-1 border-b border-slate-200/50 dark:border-white/10">
                    <span>{a.agent}</span>
                    <span className="font-mono font-bold">{a.runs} runs</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="glass-card rounded-2xl p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="font-semibold text-sm">Smart Matching Agent — Configurable Heuristic Weights</h3>
                <p className="text-xs text-slate-500">Adjust factor weights (automatically normalized to 100%). Ranking heuristics are never treated as proof.</p>
              </div>
              <button
                onClick={saveWeights}
                className="px-4 py-2 rounded-xl bg-[#3B82F6] text-white text-xs font-semibold"
              >
                Save Weights
              </button>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
              {Object.entries(weights).map(([key, val]) => (
                <div key={key} className="p-3 rounded-xl bg-slate-50 dark:bg-[#172554]/40">
                  <label htmlFor={`weight-${key}`} className="block text-[11px] font-semibold capitalize mb-1">
                    {key.replace(/_/g, ' ')}
                  </label>
                  <input
                    id={`weight-${key}`}
                    type="number"
                    min={0}
                    max={100}
                    value={val}
                    onChange={(e) => setWeights({ ...weights, [key]: Number(e.target.value) })}
                    className="w-full px-2.5 py-1.5 rounded-lg bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-xs font-mono"
                  />
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {tab === 'users' && (
        <div className="glass-card rounded-2xl p-5 overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead>
              <tr className="border-b border-slate-200 dark:border-blue-500/20 text-slate-400 uppercase">
                <th className="py-2.5 pr-4">User ID</th>
                <th className="py-2.5 pr-4">Name</th>
                <th className="py-2.5 pr-4">Email</th>
                <th className="py-2.5 pr-4">Role</th>
                <th className="py-2.5 pr-4">Status</th>
                <th className="py-2.5">Action</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.user_id} className="border-b border-slate-200/50 dark:border-white/5">
                  <td className="py-3 pr-4 font-mono">{u.user_id}</td>
                  <td className="py-3 pr-4 font-semibold">{u.name}</td>
                  <td className="py-3 pr-4">{u.email}</td>
                  <td className="py-3 pr-4 uppercase">{u.role}</td>
                  <td className="py-3 pr-4">
                    <StatusBadge value={u.account_status} />
                  </td>
                  <td className="py-3">
                    <button
                      onClick={() => toggleUserStatus(u.user_id, u.account_status)}
                      className="px-2.5 py-1 rounded-lg bg-slate-200 dark:bg-[#172554] font-semibold"
                    >
                      {u.account_status === 'active' ? 'Suspend' : 'Activate'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'reports' && (
        <div className="space-y-6">
          <div className="glass-card rounded-2xl p-5 space-y-3">
            <h3 className="font-semibold text-sm">Duplicate Detection Recommendations ({duplicates.length})</h3>
            {duplicates.length === 0 ? (
              <p className="text-xs text-slate-500">No duplicate candidates currently flagged.</p>
            ) : (
              duplicates.map((d, i) => (
                <div key={i} className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs flex justify-between">
                  <span>
                    <strong>{d.report_id}</strong> ({d.report_type}) ↔ <strong>{d.duplicate_report_id}</strong> (
                    {d.duplicate_item_name})
                  </span>
                  <span className="font-mono font-bold">{d.similarity_score}%</span>
                </div>
              ))
            )}
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            <div className="glass-card rounded-2xl p-5 space-y-2.5">
              <h3 className="font-semibold text-sm">All Lost Reports ({lost.length})</h3>
              {lost.map((l) => (
                <div key={l.lost_item_id} className="p-3 rounded-xl bg-slate-50 dark:bg-[#172554]/40 text-xs flex justify-between items-center">
                  <div>
                    <span className="font-mono text-[#06B6D4] mr-2">{l.lost_item_id}</span>
                    <strong>{l.item_name}</strong>
                  </div>
                  <StatusBadge value={l.status} />
                </div>
              ))}
            </div>
            <div className="glass-card rounded-2xl p-5 space-y-2.5">
              <h3 className="font-semibold text-sm">All Found Reports ({found.length})</h3>
              {found.map((f) => (
                <div key={f.found_item_id} className="p-3 rounded-xl bg-slate-50 dark:bg-[#172554]/40 text-xs flex justify-between items-center">
                  <div>
                    <span className="font-mono text-[#22C55E] mr-2">{f.found_item_id}</span>
                    <strong>{f.item_name}</strong>
                  </div>
                  <StatusBadge value={f.status} />
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {tab === 'disputes' && (
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="glass-card rounded-2xl p-5 space-y-3">
            <h3 className="font-semibold text-sm">Disputed Recoveries</h3>
            {recoveries.filter((r) => r.recovery_status === 'DISPUTED').length === 0 ? (
              <p className="text-xs text-slate-500">No active recovery disputes.</p>
            ) : (
              recoveries
                .filter((r) => r.recovery_status === 'DISPUTED')
                .map((r) => (
                  <div key={r.recovery_id} className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 space-y-2 text-xs">
                    <div className="font-bold">{r.recovery_id} — {r.dispute_reason}</div>
                    <div className="flex gap-2">
                      <button
                        onClick={() => resolveDispute(r.recovery_id, 'RECOVERED')}
                        className="px-3 py-1.5 rounded-lg bg-[#22C55E] text-white font-semibold"
                      >
                        Approve Recovery
                      </button>
                      <button
                        onClick={() => resolveDispute(r.recovery_id, 'REJECTED_MATCH')}
                        className="px-3 py-1.5 rounded-lg bg-[#EF4444] text-white font-semibold"
                      >
                        Reject Match
                      </button>
                    </div>
                  </div>
                ))
            )}
          </div>

          <div className="glass-card rounded-2xl p-5 space-y-3">
            <h3 className="font-semibold text-sm">Flagged Content &amp; Suspicious Matches ({flags.length})</h3>
            {flags.length === 0 ? (
              <p className="text-xs text-slate-500">No flagged items or suspicious matches.</p>
            ) : (
              flags.map((f) => (
                <div key={f.flag_id} className="p-3.5 rounded-xl bg-slate-50 dark:bg-[#172554]/50 border border-slate-200 dark:border-blue-500/20 text-xs space-y-2">
                  <div className="flex justify-between">
                    <span className="font-mono font-bold">{f.flag_id} ({f.report_id})</span>
                    <StatusBadge value={f.status} />
                  </div>
                  <p>{f.reason}</p>
                  {f.status === 'open' && (
                    <div className="flex gap-2">
                      <button
                        onClick={() => moderateFlag(f.flag_id, 'dismiss')}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-200 dark:bg-slate-800 font-semibold"
                      >
                        <CheckCircle2 className="w-3.5 h-3.5" /> Dismiss
                      </button>
                      <button
                        onClick={() => moderateFlag(f.flag_id, 'close_report')}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#EF4444] text-white font-semibold"
                      >
                        <Ban className="w-3.5 h-3.5" /> Close Report
                      </button>
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {tab === 'logs' && (
        <div className="glass-card rounded-2xl p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h3 className="font-semibold text-sm">Multi-Agent Activity Logs ({logTotal})</h3>
            <select
              value={agentFilter}
              onChange={(e) => {
                setAgentFilter(e.target.value);
                setLogPage(1);
              }}
              className="px-3 py-1.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-xs"
            >
              <option value="All">All Agents</option>
              <option value="Vision Detective Agent">Vision Detective Agent</option>
              <option value="Description Analysis Agent">Description Analysis Agent</option>
              <option value="Smart Matching Agent">Smart Matching Agent</option>
              <option value="Duplicate Detection Agent">Duplicate Detection Agent</option>
              <option value="Ownership Verification Agent">Ownership Verification Agent</option>
              <option value="Notification Agent">Notification Agent</option>
              <option value="Recovery Coordination Agent">Recovery Coordination Agent</option>
            </select>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead>
                <tr className="border-b border-slate-200 dark:border-blue-500/20 text-slate-400 uppercase">
                  <th className="py-2 pr-3">Timestamp</th>
                  <th className="py-2 pr-3">Agent</th>
                  <th className="py-2 pr-3">Report ID</th>
                  <th className="py-2 pr-3">Action</th>
                  <th className="py-2">Result</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((l) => (
                  <tr key={l.log_id} className="border-b border-slate-200/50 dark:border-white/5">
                    <td className="py-2.5 pr-3 font-mono text-[11px]">{new Date(l.timestamp).toLocaleString()}</td>
                    <td className="py-2.5 pr-3 font-semibold text-[#06B6D4]">{l.agent_name}</td>
                    <td className="py-2.5 pr-3 font-mono">{l.report_id}</td>
                    <td className="py-2.5 pr-3">{l.action}</td>
                    <td className="py-2.5 font-mono text-[11px] text-slate-500">{JSON.stringify(l.result)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="flex justify-end gap-2 text-xs">
            <button
              disabled={logPage <= 1}
              onClick={() => setLogPage((p) => p - 1)}
              className="px-3 py-1.5 rounded-lg border border-slate-300 dark:border-blue-500/30 disabled:opacity-40"
            >
              Previous
            </button>
            <button
              disabled={logPage * 12 >= logTotal}
              onClick={() => setLogPage((p) => p + 1)}
              className="px-3 py-1.5 rounded-lg border border-slate-300 dark:border-blue-500/30 disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
