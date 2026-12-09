import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Sparkles,
  Search,
  ShieldCheck,
  Bookmark,
  XCircle,
  Flag,
  Eye,
  X,
} from 'lucide-react';
import { api, resolveImageUrl } from '../services/api';
import { useToast } from '../context/ToastContext';
import { ITEM_CATEGORIES, MatchRecord } from '../types';
import { StatusBadge } from '../components/StatusBadge';

export const MatchesPage: React.FC = () => {
  const navigate = useNavigate();
  const { pushToast } = useToast();

  const [matches, setMatches] = useState<MatchRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [band, setBand] = useState('All');
  const [category, setCategory] = useState('All');
  const [selectedMatch, setSelectedMatch] = useState<MatchRecord | null>(null);

  const loadMatches = async () => {
    setLoading(true);
    try {
      const res = await api.get('/matches', {
        params: {
          search: search || undefined,
          confidence_band: band,
          category,
        },
      });
      setMatches(res.data.matches || []);
    } catch {
      pushToast('Failed to load matches.', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMatches();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [band, category]);

  const handleAction = async (matchId: string, action: 'save' | 'reject' | 'request_verification' | 'report_suspicious') => {
    try {
      await api.post(`/matches/${matchId}/action`, {
        action,
        reason: action === 'report_suspicious' ? 'User flagged match for administrator inspection.' : undefined,
      });
      if (action === 'request_verification') {
        const verRes = await api.post(`/verification/start/${matchId}`);
        pushToast('Ownership verification initiated!', 'success');
        navigate(`/verification/${verRes.data.verification.verification_id}`);
        return;
      }
      pushToast(`Match updated (${action.replace('_', ' ')}).`, 'success');
      loadMatches();
    } catch (err: any) {
      pushToast(err.response?.data?.detail || 'Could not update match.', 'error');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl sm:text-3xl font-bold flex items-center gap-2">
          <Sparkles className="w-7 h-7 text-[#06B6D4]" /> Smart Match Results
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
          Preliminary AI ranking bands comparing lost and found evidence. Private user details remain redacted.
        </p>
      </div>

      {/* Filters */}
      <div className="glass-card rounded-2xl p-4 flex flex-col md:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && loadMatches()}
            placeholder="Search by item, location, or match ID..."
            className="w-full pl-9 pr-3 py-2 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
          />
        </div>
        <select
          value={band}
          onChange={(e) => setBand(e.target.value)}
          className="px-3 py-2 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
        >
          <option value="All">All Confidence Bands</option>
          <option value="High">High Confidence (80–100%)</option>
          <option value="Medium">Medium Confidence (50–79%)</option>
          <option value="Low">Low Confidence (&lt;50%)</option>
        </select>
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="px-3 py-2 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
        >
          <option value="All">All Categories</option>
          {ITEM_CATEGORIES.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
        <button
          onClick={loadMatches}
          className="px-4 py-2 rounded-xl bg-[#3B82F6] text-white text-sm font-semibold"
        >
          Search
        </button>
      </div>

      {loading ? (
        <div className="grid md:grid-cols-2 gap-5">
          {[1, 2].map((i) => (
            <div key={i} className="h-64 rounded-2xl glass-card animate-pulse" />
          ))}
        </div>
      ) : matches.length === 0 ? (
        <div className="glass-card rounded-2xl p-12 text-center text-sm text-slate-500">
          No matches found for the selected filters.
        </div>
      ) : (
        <div className="grid lg:grid-cols-2 gap-6">
          {matches.map((m) => (
            <div key={m.match_id} className="glass-card rounded-2xl p-5 flex flex-col justify-between space-y-4">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <span className="font-mono text-xs font-bold text-[#06B6D4]">{m.match_id}</span>
                  <div className="mt-1 flex flex-wrap gap-1.5">
                    <StatusBadge value={m.confidence_band} />
                    <StatusBadge value={m.status} />
                  </div>
                </div>
                <div className="text-right">
                  <div className="font-mono text-2xl font-bold text-[#3B82F6] dark:text-[#06B6D4]">
                    {m.overall_score}%
                  </div>
                  <div className="text-[10px] text-slate-400">Heuristic Score</div>
                </div>
              </div>

              {/* Side-by-side photos */}
              <div className="grid grid-cols-2 gap-3">
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-[#172554]/50 border border-slate-200 dark:border-blue-500/20">
                  <div className="text-[10px] font-bold uppercase text-[#EF4444] mb-1.5">Lost Report</div>
                  <div className="h-28 rounded-lg overflow-hidden bg-slate-200 dark:bg-[#090F1D] mb-2 flex items-center justify-center">
                    {m.lost_item?.image_urls?.[0] ? (
                      <img
                        src={resolveImageUrl(m.lost_item.image_urls[0])}
                        alt={m.lost_item.item_name}
                        className="w-full h-full object-contain"
                      />
                    ) : (
                      <span className="text-[11px] text-slate-400">No photo</span>
                    )}
                  </div>
                  <div className="font-semibold text-xs truncate">{m.lost_item?.item_name}</div>
                  <div className="text-[11px] text-slate-500 truncate">{m.lost_item?.location}</div>
                </div>

                <div className="p-3 rounded-xl bg-slate-50 dark:bg-[#172554]/50 border border-slate-200 dark:border-blue-500/20">
                  <div className="text-[10px] font-bold uppercase text-[#22C55E] mb-1.5">Found Report</div>
                  <div className="h-28 rounded-lg overflow-hidden bg-slate-200 dark:bg-[#090F1D] mb-2 flex items-center justify-center">
                    {m.found_item?.image_urls?.[0] ? (
                      <img
                        src={resolveImageUrl(m.found_item.image_urls[0])}
                        alt={m.found_item.item_name}
                        className="w-full h-full object-contain"
                      />
                    ) : (
                      <span className="text-[11px] text-slate-400">No photo</span>
                    )}
                  </div>
                  <div className="font-semibold text-xs truncate">{m.found_item?.item_name}</div>
                  <div className="text-[11px] text-slate-500 truncate">{m.found_item?.location}</div>
                </div>
              </div>

              {/* Metrics */}
              <div className="grid grid-cols-4 gap-2 text-center text-xs">
                {[
                  ['Visual', m.visual_similarity],
                  ['Description', m.description_similarity],
                  ['Location', m.location_score],
                  ['Time', m.time_score],
                ].map(([lbl, val]) => (
                  <div key={String(lbl)} className="p-2 rounded-lg bg-slate-100 dark:bg-[#090F1D]">
                    <div className="text-[10px] text-slate-400">{lbl}</div>
                    <div className="font-mono font-bold">{val}%</div>
                  </div>
                ))}
              </div>

              {/* Actions */}
              <div className="flex flex-wrap gap-2 pt-1">
                <button
                  onClick={() => setSelectedMatch(m)}
                  className="inline-flex items-center gap-1 px-3 py-2 rounded-xl border border-slate-300 dark:border-blue-500/30 text-xs font-semibold hover:bg-slate-100 dark:hover:bg-white/5"
                >
                  <Eye className="w-3.5 h-3.5" /> Details
                </button>
                <button
                  onClick={() => handleAction(m.match_id, 'request_verification')}
                  className="inline-flex items-center gap-1 px-3 py-2 rounded-xl bg-gradient-to-r from-[#3B82F6] to-[#06B6D4] text-white text-xs font-semibold"
                >
                  <ShieldCheck className="w-3.5 h-3.5" /> Request Verification
                </button>
                <button
                  onClick={() => handleAction(m.match_id, 'save')}
                  className="inline-flex items-center gap-1 px-3 py-2 rounded-xl bg-emerald-500/15 text-emerald-600 dark:text-emerald-300 text-xs font-semibold"
                >
                  <Bookmark className="w-3.5 h-3.5" /> Save
                </button>
                <button
                  onClick={() => handleAction(m.match_id, 'reject')}
                  className="inline-flex items-center gap-1 px-3 py-2 rounded-xl bg-slate-500/15 text-slate-600 dark:text-slate-300 text-xs font-semibold"
                >
                  <XCircle className="w-3.5 h-3.5" /> Reject
                </button>
                <button
                  onClick={() => handleAction(m.match_id, 'report_suspicious')}
                  className="inline-flex items-center gap-1 px-3 py-2 rounded-xl bg-red-500/15 text-red-600 dark:text-red-300 text-xs font-semibold"
                >
                  <Flag className="w-3.5 h-3.5" /> Suspicious
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Match Detail Modal */}
      {selectedMatch && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="match-dossier-title"
          onKeyDown={(e) => e.key === 'Escape' && setSelectedMatch(null)}
          className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4"
        >
          <div className="glass-card rounded-2xl max-w-xl w-full p-6 space-y-4 bg-white dark:bg-[#101A30]">
            <div className="flex items-center justify-between">
              <h3 id="match-dossier-title" className="font-display font-bold text-lg">
                Match Dossier — {selectedMatch.match_id}
              </h3>
              <button
                type="button"
                aria-label="Close match dossier modal"
                onClick={() => setSelectedMatch(null)}
                className="p-1 rounded-lg hover:bg-slate-200 dark:hover:bg-white/10 focus:outline-none focus:ring-2 focus:ring-[#3B82F6]"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="text-xs space-y-2">
              <div className="font-semibold text-[#06B6D4]">Evidence Breakdown:</div>
              <ul className="list-disc pl-5 space-y-1 text-slate-700 dark:text-slate-200">
                {selectedMatch.reasoning.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
              <p className="text-[11px] text-slate-400 pt-2">
                Note: Preliminary ranking heuristic only. Ownership verification questions are required before handover.
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
