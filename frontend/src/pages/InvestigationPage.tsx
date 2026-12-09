import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  SearchCode,
  Eye,
  FileText,
  Sparkles,
  CheckCircle2,
  Clock,
  AlertTriangle,
  RefreshCw,
  ShieldCheck,
  MapPin,
  CalendarClock,
} from 'lucide-react';
import { api, resolveImageUrl } from '../services/api';
import { useToast } from '../context/ToastContext';
import { InvestigationRecord, MatchRecord } from '../types';
import { StatusBadge } from '../components/StatusBadge';

export const InvestigationPage: React.FC = () => {
  const { reportId } = useParams<{ reportId?: string }>();
  const navigate = useNavigate();
  const { pushToast } = useToast();

  const [allList, setAllList] = useState<InvestigationRecord[]>([]);
  const [selectedId, setSelectedId] = useState<string>(reportId || '');
  const [detail, setDetail] = useState<{
    investigation: InvestigationRecord;
    report: any;
    matches: MatchRecord[];
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [rerunning, setRerunning] = useState(false);

  useEffect(() => {
    api
      .get('/ai/investigations')
      .then((res) => {
        const list: InvestigationRecord[] = res.data.investigations || [];
        setAllList(list);
        if (!reportId && list.length > 0) {
          setSelectedId(list[0].report_id);
        }
      })
      .finally(() => setLoading(false));
  }, [reportId]);

  useEffect(() => {
    if (reportId) setSelectedId(reportId);
  }, [reportId]);

  useEffect(() => {
    if (!selectedId) return;
    setLoading(true);
    api
      .get(`/ai/investigations/${selectedId}`)
      .then((res) => setDetail(res.data))
      .catch(() => pushToast('Could not load investigation dossier.', 'error'))
      .finally(() => setLoading(false));
  }, [selectedId, pushToast]);

  const handleRerun = async () => {
    if (!selectedId) return;
    setRerunning(true);
    try {
      await api.post(`/ai/investigations/${selectedId}/run`);
      const refreshed = await api.get(`/ai/investigations/${selectedId}`);
      setDetail(refreshed.data);
      pushToast('Multi-agent AI investigation refreshed.', 'success');
    } catch (err: any) {
      pushToast(err.response?.data?.detail || 'Only owner or admin can re-run investigation.', 'error');
    } finally {
      setRerunning(false);
    }
  };

  const handleStartVerification = async (matchId: string) => {
    try {
      const res = await api.post(`/verification/start/${matchId}`);
      pushToast('Ownership Verification session initialized!', 'success');
      navigate(`/verification/${res.data.verification.verification_id}`);
    } catch (err: any) {
      pushToast(err.response?.data?.detail || 'Could not start verification.', 'error');
    }
  };

  const inv = detail?.investigation;
  const rep = detail?.report;
  const matches = detail?.matches || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold flex items-center gap-2.5">
            <SearchCode className="w-7 h-7 text-[#06B6D4]" /> AI Detective Investigation Center
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-300 mt-0.5">
            Inspect Vision Detective extraction, semantic description NLP, 7-step timeline, and weighted match reasoning.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={selectedId}
            onChange={(e) => {
              setSelectedId(e.target.value);
              navigate(`/investigation/${e.target.value}`);
            }}
            className="px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#101A30] border border-slate-300 dark:border-blue-500/30 text-xs font-semibold max-w-xs"
          >
            {allList.map((item) => (
              <option key={item.report_id} value={item.report_id}>
                [{item.report_type.toUpperCase()}] {item.report_id} — {item.report?.item_name || item.vision_analysis.primary_object}
              </option>
            ))}
          </select>

          <button
            onClick={handleRerun}
            disabled={rerunning || !selectedId}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-gradient-to-r from-[#3B82F6] to-[#06B6D4] text-white text-xs font-semibold disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${rerunning ? 'animate-spin' : ''}`} />
            Re-run Agents
          </button>
        </div>
      </div>

      {loading && !detail ? (
        <div className="h-64 rounded-2xl glass-card animate-pulse" />
      ) : !inv || !rep ? (
        <div className="glass-card rounded-2xl p-10 text-center text-sm text-slate-500">
          Select a report above or submit a new lost/found item to start an AI investigation.
        </div>
      ) : (
        <>
          {/* Caution Banner */}
          <div className="p-3.5 rounded-xl bg-blue-500/10 border border-blue-500/30 text-xs flex flex-wrap items-center justify-between gap-2">
            <span>
              <strong>Investigation Integrity Policy:</strong> Shared categories never mean identical objects. Every match
              confidence score is a preliminary heuristic ranking band and requires separate ownership verification.
            </span>
            <StatusBadge value={inv.ai_mode === 'gemini' ? 'Live Gemini AI' : 'Demo Heuristic Mode'} />
          </div>

          {/* Duplicate Alert if found */}
          {inv.duplicate_candidates?.length > 0 && (
            <div className="p-4 rounded-xl bg-amber-500/15 border border-amber-500/30 flex items-start gap-3 text-xs">
              <AlertTriangle className="w-5 h-5 text-[#F59E0B] shrink-0" />
              <div>
                <strong>Duplicate Detection Agent Notice:</strong> Found {inv.duplicate_candidates.length} similar{' '}
                {inv.report_type} report(s) ({inv.duplicate_candidates[0].duplicate_report_id} —{' '}
                {inv.duplicate_candidates[0].similarity_score}% similar). Flagged for admin merge review; never auto-deleted.
              </div>
            </div>
          )}

          {/* Top Grid: Photos + Vision Detective + Description Analysis */}
          <div className="grid lg:grid-cols-12 gap-6">
            {/* Photos & Report Metadata */}
            <div className="lg:col-span-4 glass-card rounded-2xl p-5 space-y-4">
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs font-bold text-[#06B6D4]">{inv.report_id}</span>
                <StatusBadge value={rep.status} />
              </div>
              <div className="rounded-xl overflow-hidden bg-slate-100 dark:bg-[#090F1D] border border-slate-200 dark:border-blue-500/20 h-52 flex items-center justify-center">
                {rep.image_urls?.[0] ? (
                  <img
                    src={resolveImageUrl(rep.image_urls[0])}
                    alt={rep.item_name}
                    className="w-full h-full object-contain"
                  />
                ) : (
                  <span className="text-xs text-slate-400">No photograph attached</span>
                )}
              </div>
              <div>
                <h2 className="font-display font-bold text-lg">{rep.item_name}</h2>
                <p className="text-xs text-slate-600 dark:text-slate-300 mt-1">{rep.description}</p>
              </div>
              <div className="space-y-1.5 text-xs text-slate-600 dark:text-slate-300 pt-2 border-t border-slate-200 dark:border-blue-500/20">
                <div className="flex items-center gap-2">
                  <MapPin className="w-3.5 h-3.5 text-[#06B6D4]" /> {rep.location}
                </div>
                <div className="flex items-center gap-2">
                  <CalendarClock className="w-3.5 h-3.5 text-[#3B82F6]" /> {rep.lost_date || rep.found_date} at{' '}
                  {rep.lost_time || rep.found_time}
                </div>
              </div>
            </div>

            {/* Agent 1: Vision Detective */}
            <div className="lg:col-span-4 glass-card rounded-2xl p-5 space-y-3">
              <div className="flex items-center gap-2 font-semibold text-sm text-[#06B6D4]">
                <Eye className="w-4 h-4" /> Vision Detective Agent
              </div>
              <div className="grid grid-cols-2 gap-2.5 text-xs">
                <div className="p-2.5 rounded-xl bg-slate-50 dark:bg-[#172554]/50">
                  <div className="text-slate-400 text-[10px] uppercase">Detected Object</div>
                  <div className="font-semibold mt-0.5">{inv.vision_analysis.primary_object}</div>
                </div>
                <div className="p-2.5 rounded-xl bg-slate-50 dark:bg-[#172554]/50">
                  <div className="text-slate-400 text-[10px] uppercase">Category Prediction</div>
                  <div className="font-semibold mt-0.5">{inv.vision_analysis.predicted_category}</div>
                </div>
                <div className="p-2.5 rounded-xl bg-slate-50 dark:bg-[#172554]/50">
                  <div className="text-slate-400 text-[10px] uppercase">Visible Colours</div>
                  <div className="font-semibold mt-0.5">{inv.vision_analysis.visible_colours.join(', ')}</div>
                </div>
                <div className="p-2.5 rounded-xl bg-slate-50 dark:bg-[#172554]/50">
                  <div className="text-slate-400 text-[10px] uppercase">Brand ID</div>
                  <div className="font-semibold mt-0.5">{inv.vision_analysis.identified_brand}</div>
                </div>
              </div>
              <div className="text-xs">
                <div className="font-semibold mb-1">Distinguishing Visual Features:</div>
                <div className="flex flex-wrap gap-1.5">
                  {inv.vision_analysis.distinguishing_features.map((f, i) => (
                    <span key={i} className="px-2 py-0.5 rounded-lg bg-[#06B6D4]/15 text-[#06B6D4] border border-[#06B6D4]/30">
                      {f}
                    </span>
                  ))}
                </div>
              </div>
              <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
                {inv.vision_analysis.structured_visual_description}
              </p>
              <p className="text-[11px] text-slate-400 italic">{inv.vision_analysis.confidence_note}</p>
            </div>

            {/* Agent 2: Description Analysis */}
            <div className="lg:col-span-4 glass-card rounded-2xl p-5 space-y-3">
              <div className="flex items-center gap-2 font-semibold text-sm text-[#3B82F6]">
                <FileText className="w-4 h-4" /> Description Analysis Agent
              </div>
              <div className="text-xs">
                <div className="font-semibold mb-1">Extracted Keywords:</div>
                <div className="flex flex-wrap gap-1.5">
                  {inv.description_analysis.keywords.slice(0, 10).map((kw, i) => (
                    <span key={i} className="px-2 py-0.5 rounded-lg bg-[#3B82F6]/15 text-[#3B82F6] dark:text-blue-300">
                      #{kw}
                    </span>
                  ))}
                </div>
              </div>
              {inv.description_analysis.synonyms.length > 0 && (
                <div className="text-xs">
                  <div className="font-semibold mb-1">Expanded Campus Synonyms:</div>
                  <div className="flex flex-wrap gap-1.5">
                    {inv.description_analysis.synonyms.slice(0, 8).map((s, i) => (
                      <span key={i} className="px-2 py-0.5 rounded-lg bg-slate-200 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                        {s}
                      </span>
                    ))}
                  </div>
                </div>
              )}
              <div className="p-3 rounded-xl bg-slate-50 dark:bg-[#172554]/50 text-xs">
                <div className="text-[10px] uppercase text-slate-400 font-semibold">Normalized Summary</div>
                <div className="mt-0.5">{inv.description_analysis.normalized_summary}</div>
              </div>
              {inv.description_analysis.conflicting_claims?.length > 0 && (
                <div className="p-2.5 rounded-xl bg-amber-500/15 text-amber-700 dark:text-amber-300 text-xs">
                  <strong>Conflict Check:</strong> {inv.description_analysis.conflicting_claims.join('; ')}
                </div>
              )}
            </div>
          </div>

          {/* 7-Step Investigation Timeline */}
          <div className="glass-card rounded-2xl p-6">
            <h2 className="font-display font-bold text-lg mb-4">7-Stage Autonomous Investigation Timeline</h2>
            <div className="grid sm:grid-cols-2 lg:grid-cols-7 gap-3">
              {inv.timeline.map((st) => (
                <div
                  key={st.step}
                  className={`p-3.5 rounded-xl border text-xs flex flex-col justify-between ${
                    st.status === 'completed'
                      ? 'bg-[#22C55E]/10 border-[#22C55E]/30'
                      : 'bg-slate-100 dark:bg-[#172554]/40 border-slate-200 dark:border-blue-500/20 opacity-80'
                  }`}
                >
                  <div>
                    <div className="flex items-center justify-between mb-1.5">
                      <span className="font-mono font-bold text-[11px]">STEP {st.step}</span>
                      {st.status === 'completed' ? (
                        <CheckCircle2 className="w-4 h-4 text-[#22C55E]" />
                      ) : (
                        <Clock className="w-4 h-4 text-[#F59E0B]" />
                      )}
                    </div>
                    <div className="font-semibold mb-1">{st.title}</div>
                    <p className="text-[11px] text-slate-600 dark:text-slate-300 leading-snug">{st.detail}</p>
                  </div>
                  <div className="text-[10px] text-slate-400 mt-2 pt-1.5 border-t border-slate-200/50 dark:border-white/10">
                    {st.agent}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Candidate Matches & Reasoning */}
          <div className="glass-card rounded-2xl p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-display font-bold text-lg flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-[#06B6D4]" /> Potential Matching Reports ({matches.length})
              </h2>
              <Link to="/matches" className="text-xs font-semibold text-[#3B82F6] hover:underline">
                Open Match Center
              </Link>
            </div>

            {matches.length === 0 ? (
              <p className="text-sm text-slate-500 py-6 text-center">
                No candidate matches above 35% threshold yet. Orchestrator will automatically re-check as new reports arrive.
              </p>
            ) : (
              <div className="space-y-4">
                {matches.map((m) => (
                  <div
                    key={m.match_id}
                    className="p-5 rounded-2xl bg-slate-50 dark:bg-[#172554]/50 border border-slate-200 dark:border-blue-500/25 space-y-4"
                  >
                    <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                      <div className="flex items-center gap-4">
                        {m.candidate_report?.image_urls?.[0] && (
                          <img
                            src={resolveImageUrl(m.candidate_report.image_urls[0])}
                            alt="Candidate"
                            className="w-16 h-16 rounded-xl object-cover border border-slate-300 dark:border-blue-500/30"
                          />
                        )}
                        <div>
                          <div className="font-mono text-xs text-[#06B6D4]">{m.match_id}</div>
                          <div className="font-bold text-base">
                            {m.candidate_report?.item_name || m.found_item_id}
                          </div>
                          <div className="text-xs text-slate-500 dark:text-slate-400">
                            {m.candidate_report?.location} &bull; {m.candidate_report?.colour}
                          </div>
                        </div>
                      </div>
                      <div className="flex flex-wrap items-center gap-2.5">
                        <div className="text-right">
                          <div className="font-mono text-2xl font-bold text-[#06B6D4]">{m.overall_score}%</div>
                          <StatusBadge value={m.confidence_band} />
                        </div>
                        <button
                          onClick={() => handleStartVerification(m.match_id)}
                          className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-gradient-to-r from-[#3B82F6] to-[#06B6D4] text-white text-xs font-semibold"
                        >
                          <ShieldCheck className="w-4 h-4" /> Verify Ownership
                        </button>
                      </div>
                    </div>

                    {/* Factor bars */}
                    <div className="grid sm:grid-cols-5 gap-3 text-xs">
                      {[
                        ['Visual (30%)', m.visual_similarity],
                        ['Description (25%)', m.description_similarity],
                        ['Features (20%)', m.distinguishing_feature_score],
                        ['Location (10%)', m.location_score],
                        ['Time (10%)', m.time_score],
                      ].map(([lbl, val]) => (
                        <div key={String(lbl)} className="p-2.5 rounded-xl bg-white dark:bg-[#090F1D]">
                          <div className="flex justify-between mb-1">
                            <span className="text-slate-500">{lbl}</span>
                            <span className="font-mono font-bold">{val}%</span>
                          </div>
                          <div className="h-1.5 rounded-full bg-slate-200 dark:bg-slate-800">
                            <div
                              className="h-full rounded-full bg-[#3B82F6]"
                              style={{ width: `${Math.min(100, Number(val))}%` }}
                            />
                          </div>
                        </div>
                      ))}
                    </div>

                    {/* Reasoning */}
                    <div className="text-xs space-y-1 text-slate-600 dark:text-slate-300">
                      <div className="font-semibold text-slate-800 dark:text-slate-100">Smart Matching Agent Reasoning:</div>
                      <ul className="list-disc pl-5 space-y-0.5">
                        {m.reasoning.map((r, idx) => (
                          <li key={idx}>{r}</li>
                        ))}
                      </ul>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
};
