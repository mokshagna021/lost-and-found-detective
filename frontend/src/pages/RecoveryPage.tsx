import React, { useEffect, useState } from 'react';
import { Route, MapPin, CalendarClock, CheckCircle2, AlertOctagon, ShieldCheck } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { MatchRecord, RecoveryRecord } from '../types';
import { StatusBadge } from '../components/StatusBadge';

const PIPELINE_STEPS = [
  'REPORTED',
  'MATCH FOUND',
  'VERIFICATION PENDING',
  'VERIFIED',
  'HANDOVER SCHEDULED',
  'RECOVERED',
];

export const RecoveryPage: React.FC = () => {
  const { user } = useAuth();
  const { pushToast } = useToast();

  const [recoveries, setRecoveries] = useState<RecoveryRecord[]>([]);
  const [verifiedMatches, setVerifiedMatches] = useState<MatchRecord[]>([]);
  const [suggestedLocations, setSuggestedLocations] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);

  const [selectedMatchId, setSelectedMatchId] = useState('');
  const [location, setLocation] = useState('Campus Security Desk (Main Gate)');
  const [proposedTime, setProposedTime] = useState('2026-12-09 15:00');
  const [notes, setNotes] = useState('');

  const loadAll = async () => {
    setLoading(true);
    try {
      const [recRes, matchRes] = await Promise.all([api.get('/recovery'), api.get('/matches')]);
      setRecoveries(recRes.data.recoveries || []);
      setSuggestedLocations(recRes.data.suggested_locations || []);
      const eligible = (matchRes.data.matches || []).filter(
        (m: MatchRecord) => m.verification_status === 'Verification Passed' && !m.recovery_id
      );
      setVerifiedMatches(eligible);
      if (eligible.length > 0 && !selectedMatchId) {
        setSelectedMatchId(eligible[0].match_id);
      }
    } catch {
      pushToast('Failed to load recovery data.', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSchedule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedMatchId) return;
    try {
      await api.post('/recovery/schedule', {
        match_id: selectedMatchId,
        handover_location: location,
        proposed_time: proposedTime,
        notes,
      });
      pushToast('Safe handover scheduled and both parties notified!', 'success');
      setNotes('');
      loadAll();
    } catch (err: any) {
      pushToast(err.response?.data?.detail || 'Could not schedule handover.', 'error');
    }
  };

  const handleConfirm = async (recoveryId: string) => {
    try {
      const res = await api.post(`/recovery/${recoveryId}/confirm`, { confirmed: true });
      pushToast(`Handover status: ${res.data.recovery.recovery_status}`, 'success');
      loadAll();
    } catch (err: any) {
      pushToast(err.response?.data?.detail || 'Confirmation failed.', 'error');
    }
  };

  const handleDispute = async (recoveryId: string) => {
    const reason = window.prompt('Enter dispute reason for Administrator review:');
    if (!reason || reason.trim().length < 5) return;
    try {
      await api.post(`/recovery/${recoveryId}/dispute`, { reason });
      pushToast('Case escalated to Administrator Dispute queue.', 'warning');
      loadAll();
    } catch (err: any) {
      pushToast(err.response?.data?.detail || 'Could not raise dispute.', 'error');
    }
  };

  const activeIndex = (status: string) => {
    const idx = PIPELINE_STEPS.indexOf(status);
    return idx === -1 ? 0 : idx;
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl sm:text-3xl font-bold flex items-center gap-2">
          <Route className="w-7 h-7 text-[#06B6D4]" /> Recovery &amp; Handover Tracking
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
          Coordinate safe public campus handovers. Items are marked RECOVERED only after dual confirmation or admin approval.
        </p>
      </div>

      {/* Pipeline Legend */}
      <div className="glass-card rounded-2xl p-5">
        <div className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-3">
          Standard Recovery Workflow
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2 text-center text-xs">
          {PIPELINE_STEPS.map((st, idx) => (
            <div key={st} className="p-2.5 rounded-xl bg-slate-100 dark:bg-[#172554]/50 border border-slate-200 dark:border-blue-500/20 font-semibold">
              <div className="text-[10px] text-[#06B6D4] font-mono">STAGE {idx + 1}</div>
              <div className="mt-0.5">{st}</div>
            </div>
          ))}
        </div>
        <div className="mt-3 flex flex-wrap gap-2 text-[11px] text-slate-500">
          <span>Also supported:</span>
          {['NO_MATCH_FOUND', 'REJECTED_MATCH', 'DISPUTED', 'EXPIRED'].map((s) => (
            <span key={s} className="px-2 py-0.5 rounded bg-slate-200/70 dark:bg-slate-800 font-mono">
              {s}
            </span>
          ))}
        </div>
      </div>

      {/* Schedule new handover for verified matches */}
      {verifiedMatches.length > 0 && (
        <form onSubmit={handleSchedule} className="glass-card rounded-2xl p-6 space-y-4 border-[#22C55E]/30">
          <h2 className="font-semibold text-base flex items-center gap-2 text-[#22C55E]">
            <ShieldCheck className="w-5 h-5" /> Schedule Safe Handover for Verified Match
          </h2>
          <div className="grid sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold mb-1">Verified Match</label>
              <select
                value={selectedMatchId}
                onChange={(e) => setSelectedMatchId(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-xs"
              >
                {verifiedMatches.map((m) => (
                  <option key={m.match_id} value={m.match_id}>
                    {m.match_id} — {m.lost_item?.item_name} ({m.overall_score}%)
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Safe Campus Handover Point</label>
              <select
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-xs"
              >
                {(suggestedLocations.length > 0
                  ? suggestedLocations
                  : ['Campus Security Desk (Main Gate)', 'Central Library Information Counter', 'Student Union Reception Desk']
                ).map((loc) => (
                  <option key={loc} value={loc}>
                    {loc}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Proposed Handover Time</label>
              <input
                required
                value={proposedTime}
                onChange={(e) => setProposedTime(e.target.value)}
                placeholder="YYYY-MM-DD HH:MM"
                className="w-full px-3 py-2 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-xs"
              />
            </div>
          </div>
          <div className="flex flex-col sm:flex-row gap-3">
            <input
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Optional handover coordination notes (no private phone numbers needed)..."
              className="flex-1 px-3 py-2 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-xs"
            />
            <button
              type="submit"
              className="px-5 py-2.5 rounded-xl bg-[#22C55E] text-white text-xs font-semibold shrink-0"
            >
              Confirm Schedule
            </button>
          </div>
        </form>
      )}

      {/* Active & Historical Recoveries */}
      {loading ? (
        <div className="h-48 glass-card rounded-2xl animate-pulse" />
      ) : recoveries.length === 0 ? (
        <div className="glass-card rounded-2xl p-10 text-center text-sm text-slate-500">
          No scheduled handovers yet. Complete Ownership Verification on a match to schedule a safe handover.
        </div>
      ) : (
        <div className="space-y-4">
          {recoveries.map((r) => {
            const stepIdx = activeIndex(r.recovery_status);
            return (
              <div key={r.recovery_id} className="glass-card rounded-2xl p-6 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="font-mono text-xs text-[#06B6D4]">
                      {r.recovery_id} &bull; Match {r.match_id}
                    </div>
                    <h3 className="font-display font-bold text-lg">
                      {r.lost_item?.item_name || r.lost_item_id}
                    </h3>
                  </div>
                  <StatusBadge value={r.recovery_status} />
                </div>

                {/* Progress bar */}
                <div className="grid grid-cols-6 gap-1.5">
                  {PIPELINE_STEPS.map((st, idx) => (
                    <div
                      key={st}
                      className={`h-2 rounded-full ${
                        r.recovery_status === 'DISPUTED'
                          ? 'bg-[#EF4444]/60'
                          : idx <= stepIdx
                          ? 'bg-gradient-to-r from-[#3B82F6] to-[#22C55E]'
                          : 'bg-slate-200 dark:bg-slate-800'
                      }`}
                      title={st}
                    />
                  ))}
                </div>

                <div className="grid sm:grid-cols-3 gap-3 text-xs">
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-[#172554]/50 flex items-center gap-2">
                    <MapPin className="w-4 h-4 text-[#06B6D4] shrink-0" />
                    <span>{r.handover_location}</span>
                  </div>
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-[#172554]/50 flex items-center gap-2">
                    <CalendarClock className="w-4 h-4 text-[#3B82F6] shrink-0" />
                    <span>{r.proposed_time}</span>
                  </div>
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-[#172554]/50 flex items-center justify-between">
                    <span>Confirmations:</span>
                    <span className="font-mono font-bold">
                      Owner {r.owner_confirmation ? '✓' : '…'} | Finder {r.finder_confirmation ? '✓' : '…'}
                    </span>
                  </div>
                </div>

                {r.dispute_reason && (
                  <div className="p-3 rounded-xl bg-red-500/15 border border-red-500/30 text-xs text-red-700 dark:text-red-200">
                    <strong>Dispute Logged:</strong> {r.dispute_reason}
                  </div>
                )}

                {r.recovery_status !== 'RECOVERED' && (
                  <div className="flex flex-wrap gap-2.5">
                    <button
                      onClick={() => handleConfirm(r.recovery_id)}
                      className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#22C55E] text-white text-xs font-semibold"
                    >
                      <CheckCircle2 className="w-4 h-4" />
                      {user?.role === 'finder'
                        ? 'Mark Handed Over (Finder)'
                        : user?.role === 'admin'
                        ? 'Admin Approve Recovery'
                        : 'Confirm Item Received (Owner)'}
                    </button>
                    {r.recovery_status !== 'DISPUTED' && (
                      <button
                        onClick={() => handleDispute(r.recovery_id)}
                        className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-red-500/15 text-red-600 dark:text-red-300 border border-red-500/30 text-xs font-semibold"
                      >
                        <AlertOctagon className="w-4 h-4" /> Escalate Dispute
                      </button>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
