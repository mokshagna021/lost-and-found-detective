import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ShieldCheck, Lock, AlertTriangle, CheckCircle2, XCircle, Loader2 } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { VerificationRecord } from '../types';
import { StatusBadge } from '../components/StatusBadge';

export const VerificationPage: React.FC = () => {
  const { verificationId } = useParams<{ verificationId?: string }>();
  const { user } = useAuth();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const [list, setList] = useState<VerificationRecord[]>([]);
  const [selectedId, setSelectedId] = useState<string>(verificationId || '');
  const [active, setActive] = useState<VerificationRecord | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [adminNotes, setAdminNotes] = useState('');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const loadList = async () => {
    setLoading(true);
    try {
      const res = await api.get('/verification');
      const items: VerificationRecord[] = res.data.verifications || [];
      setList(items);
      if (!selectedId && items.length > 0) {
        setSelectedId(items[0].verification_id);
      }
    } catch {
      pushToast('Failed to load verification cases.', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadList();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (verificationId) setSelectedId(verificationId);
  }, [verificationId]);

  useEffect(() => {
    if (!selectedId) {
      setActive(null);
      return;
    }
    api
      .get(`/verification/${selectedId}`)
      .then((res) => {
        const v: VerificationRecord = res.data.verification;
        setActive(v);
        const init: Record<string, string> = {};
        v.questions.forEach((q) => {
          const prev = v.claimant_responses?.find((r) => r.question_id === q.question_id);
          init[q.question_id] = prev?.answer || '';
        });
        setAnswers(init);
      })
      .catch(() => {});
  }, [selectedId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!active) return;
    setSubmitting(true);
    try {
      const payload = {
        responses: active.questions.map((q) => ({
          question_id: q.question_id,
          answer: answers[q.question_id] || '',
        })),
      };
      const res = await api.post(`/verification/${active.verification_id}/submit`, payload);
      setActive(res.data.verification);
      pushToast(`Verification evaluated: ${res.data.verification.verification_status}`, 'success');
      loadList();
    } catch (err: any) {
      pushToast(err.response?.data?.detail || 'Submission failed.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  const handleAdminDecision = async (decision: 'Verification Passed' | 'Verification Rejected') => {
    if (!active) return;
    try {
      const res = await api.post(`/verification/${active.verification_id}/admin-decision`, {
        decision,
        notes: adminNotes,
      });
      setActive(res.data.verification);
      pushToast(`Administrator decision recorded: ${decision}`, 'success');
      loadList();
    } catch (err: any) {
      pushToast(err.response?.data?.detail || 'Admin decision failed.', 'error');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl sm:text-3xl font-bold flex items-center gap-2">
          <ShieldCheck className="w-7 h-7 text-[#06B6D4]" /> AI Ownership Verification
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
          Claimants answer non-leading private questions. Confidential reference answers are encrypted and never disclosed.
        </p>
      </div>

      {/* Security Rules Banner */}
      <div className="p-4 rounded-2xl bg-[#101A30] text-slate-200 border border-blue-500/30 text-xs flex items-start gap-3">
        <Lock className="w-5 h-5 text-[#06B6D4] shrink-0 mt-0.5" />
        <div>
          <strong>Zero-Leak Verification Protocol:</strong> AI confidence scores never serve as standalone proof of
          ownership. No biometric/facial recognition is used. High-risk categories (Identity Cards, Wallets, Electronics,
          Jewellery) always require Administrator approval before release.
        </div>
      </div>

      {loading ? (
        <div className="h-64 rounded-2xl glass-card animate-pulse" />
      ) : list.length === 0 ? (
        <div className="glass-card rounded-2xl p-10 text-center text-sm text-slate-500">
          No active verification cases yet. Open Smart Matches or AI Investigation and click "Verify Ownership" on a candidate match.
        </div>
      ) : (
        <div className="grid lg:grid-cols-12 gap-6">
          {/* Case Selector */}
          <div className="lg:col-span-4 space-y-2.5">
            {list.map((item) => (
              <button
                key={item.verification_id}
                onClick={() => {
                  setSelectedId(item.verification_id);
                  navigate(`/verification/${item.verification_id}`);
                }}
                className={`w-full text-left p-4 rounded-2xl border transition ${
                  selectedId === item.verification_id
                    ? 'bg-[#3B82F6]/15 border-[#3B82F6]'
                    : 'glass-card hover:border-[#06B6D4]/40'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs text-[#06B6D4] font-bold">{item.verification_id}</span>
                  <span className="font-mono text-xs font-bold">{item.verification_score}%</span>
                </div>
                <div className="font-semibold text-sm mt-1">{item.item_name}</div>
                <div className="mt-2">
                  <StatusBadge value={item.verification_status} />
                </div>
              </button>
            ))}
          </div>

          {/* Active Verification Detail */}
          <div className="lg:col-span-8">
            {active && (
              <div className="glass-card rounded-2xl p-6 space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-200 dark:border-blue-500/20">
                  <div>
                    <div className="font-mono text-xs text-[#06B6D4]">
                      {active.verification_id} &bull; Match {active.match_id}
                    </div>
                    <h2 className="font-display text-xl font-bold mt-0.5">Claimant Verification Challenge</h2>
                  </div>
                  <div className="flex items-center gap-2.5">
                    <span className="font-mono text-lg font-bold">{active.verification_score}%</span>
                    <StatusBadge value={active.verification_status} />
                  </div>
                </div>

                {active.high_risk && (
                  <div className="p-3 rounded-xl bg-amber-500/15 border border-amber-500/30 text-xs flex items-center gap-2 text-amber-800 dark:text-amber-200">
                    <AlertTriangle className="w-4 h-4 text-[#F59E0B] shrink-0" />
                    High-risk belonging policy active: requires Administrator review even after high answer consistency.
                  </div>
                )}

                {active.flagged_reasons?.length > 0 && (
                  <div className="p-3 rounded-xl bg-slate-100 dark:bg-[#172554]/60 text-xs space-y-1">
                    <div className="font-semibold">Agent Assessment Notes:</div>
                    <ul className="list-disc pl-5">
                      {active.flagged_reasons.map((r, i) => (
                        <li key={i}>{r}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <form onSubmit={handleSubmit} className="space-y-4">
                  {active.questions.map((q, idx) => (
                    <div key={q.question_id}>
                      <label className="block text-xs font-semibold mb-1.5">
                        Q{idx + 1}. {q.question}
                      </label>
                      <input
                        required
                        disabled={user?.role === 'finder'}
                        value={answers[q.question_id] || ''}
                        onChange={(e) => setAnswers({ ...answers, [q.question_id]: e.target.value })}
                        placeholder="Enter specific non-sensitive details..."
                        className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm disabled:opacity-60"
                      />
                    </div>
                  ))}

                  {(user?.role === 'student' || user?.role === 'admin') && (
                    <button
                      type="submit"
                      disabled={submitting}
                      className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-[#3B82F6] to-[#06B6D4] text-white text-sm font-semibold disabled:opacity-50"
                    >
                      {submitting && <Loader2 className="w-4 h-4 animate-spin" />}
                      Submit Verification Answers
                    </button>
                  )}
                </form>

                {active.verification_status === 'Verification Passed' && (
                  <div className="p-4 rounded-xl bg-[#22C55E]/15 border border-[#22C55E]/30 flex items-center justify-between gap-3">
                    <span className="text-xs font-semibold text-emerald-700 dark:text-emerald-200">
                      Ownership verified! Proceed to Recovery Tracking to schedule a safe campus handover.
                    </span>
                    <button
                      onClick={() => navigate('/recovery')}
                      className="px-3.5 py-2 rounded-xl bg-[#22C55E] text-white text-xs font-semibold shrink-0"
                    >
                      Schedule Handover
                    </button>
                  </div>
                )}

                {user?.role === 'admin' && (
                  <div className="pt-4 border-t border-slate-200 dark:border-blue-500/20 space-y-3">
                    <div className="text-xs font-bold uppercase tracking-wider text-amber-500">
                      Administrator Manual Review Controls
                    </div>
                    <input
                      value={adminNotes}
                      onChange={(e) => setAdminNotes(e.target.value)}
                      placeholder="Reviewer decision rationale (e.g. checked physical proof at Security Desk)..."
                      className="w-full px-3.5 py-2 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-xs"
                    />
                    <div className="flex flex-wrap gap-2.5">
                      <button
                        type="button"
                        onClick={() => handleAdminDecision('Verification Passed')}
                        className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#22C55E] text-white text-xs font-semibold"
                      >
                        <CheckCircle2 className="w-4 h-4" /> Approve Ownership
                      </button>
                      <button
                        type="button"
                        onClick={() => handleAdminDecision('Verification Rejected')}
                        className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#EF4444] text-white text-xs font-semibold"
                      >
                        <XCircle className="w-4 h-4" /> Reject Claim
                      </button>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
