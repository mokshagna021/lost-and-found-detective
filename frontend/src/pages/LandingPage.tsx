import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  SearchCode,
  ShieldCheck,
  Sparkles,
  Radar,
  BellRing,
  Route,
  ArrowRight,
  Cpu,
  CheckCircle2,
  Sun,
  Moon,
  Lock,
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { DetectiveLogo } from '../components/DetectiveLogo';

interface ShowcaseData {
  stats: {
    items_reported: number;
    matches_discovered: number;
    belongings_recovered: number;
    ai_mode: string;
  };
  sample_match: {
    match_id: string;
    lost_title: string;
    found_title: string;
    category: string;
    overall_score: number;
    confidence_band: string;
    visual_similarity: number;
    description_similarity: number;
    distinguishing_feature_score: number;
    location_score: number;
    time_score: number;
    reasoning: string[];
    is_sample_demo: boolean;
  } | null;
}

export const LandingPage: React.FC = () => {
  const { user } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [showcase, setShowcase] = useState<ShowcaseData | null>(null);
  const [demoTab, setDemoTab] = useState<'wallet' | 'bag' | 'bottle'>('wallet');

  useEffect(() => {
    let active = true;
    const loadShowcase = () => {
      api
        .get('/ai/public-showcase', { timeout: 5000 })
        .then((res) => {
          if (active) setShowcase(res.data);
        })
        .catch(() => {});
    };

    if (user) {
      loadShowcase();
      return () => {
        active = false;
      };
    }

    // Defer optional live telemetry fetch until user interaction so initial cold page loads have no Render dependency chain.
    const onFirstInteraction = () => {
      window.removeEventListener('pointerdown', onFirstInteraction);
      window.removeEventListener('keydown', onFirstInteraction);
      loadShowcase();
    };
    window.addEventListener('pointerdown', onFirstInteraction, { once: true, passive: true });
    window.addEventListener('keydown', onFirstInteraction, { once: true, passive: true });

    return () => {
      active = false;
      window.removeEventListener('pointerdown', onFirstInteraction);
      window.removeEventListener('keydown', onFirstInteraction);
    };
  }, [user]);

  const interactiveDemos = {
    wallet: {
      lost: 'Black Leather Bifold Wallet — Central Library 2F',
      found: 'Black Wallet (Tan Seam) — Library Print Kiosk',
      visual: 92,
      description: 88,
      features: 86,
      overall: 89.4,
      band: 'High Confidence (80-100%)',
      reason: 'Tan bottom stitching, brass corner clip, and Library zone alignment detected.',
    },
    bag: {
      lost: 'Charcoal Laptop Bag (Hex Sticker) — Engineering E-204',
      found: 'Grey Messenger Bag + Cyan-Gold Sticker — E-204',
      visual: 94,
      description: 89,
      features: 91,
      overall: 92.1,
      band: 'High Confidence (80-100%)',
      reason: 'Distinctive cyan-gold hexagonal sticker & SwissGear silhouette matched across photos.',
    },
    bottle: {
      lost: 'Blue Insulated Bottle — Campus Cafeteria',
      found: 'Teal Metal Flask — Sports Track Bleachers',
      visual: 64,
      description: 58,
      features: 38,
      overall: 55.8,
      band: 'Medium Confidence (50-79%)',
      reason: 'Colour and bottle category align, but campus wings differ; requires verification.',
    },
  };

  const activeDemo = interactiveDemos[demoTab];

  return (
    <div className="min-h-screen bg-[#F5F7FB] dark:bg-[#090F1D] text-[#101A30] dark:text-white">
      {/* Navbar */}
      <header className="sticky top-0 z-30 bg-white/80 dark:bg-[#101A30]/80 backdrop-blur-md border-b border-slate-200 dark:border-blue-500/20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <DetectiveLogo />
          <div className="flex items-center gap-3">
            <button
              onClick={toggleTheme}
              className="p-2 rounded-xl border border-slate-200 dark:border-blue-500/25 hover:bg-slate-100 dark:hover:bg-white/10"
              aria-label="Toggle theme"
            >
              {theme === 'dark' ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-[#172554]" />}
            </button>
            {user ? (
              <Link
                to="/dashboard"
                className="px-4 py-2 rounded-xl bg-gradient-to-r from-[#3B82F6] to-[#06B6D4] text-white text-sm font-semibold shadow-md shadow-blue-500/25 hover:opacity-95"
              >
                Open Dashboard
              </Link>
            ) : (
              <>
                <Link
                  to="/auth?mode=login"
                  className="px-4 py-2 rounded-xl text-sm font-semibold border border-slate-300 dark:border-blue-400/30 hover:bg-slate-100 dark:hover:bg-white/5"
                >
                  Login
                </Link>
                <Link
                  to="/auth?mode=register"
                  className="px-4 py-2 rounded-xl bg-gradient-to-r from-[#3B82F6] to-[#06B6D4] text-white text-sm font-semibold shadow-md shadow-blue-500/25 hover:opacity-95"
                >
                  Register
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden detective-grid-bg pt-14 pb-20 px-4 sm:px-6">
        <div className="max-w-7xl mx-auto grid lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-7 space-y-6">
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#3B82F6]/10 border border-[#3B82F6]/30 text-[#3B82F6] dark:text-[#06B6D4] text-xs font-semibold">
              <Radar className="w-4 h-4 animate-spin" style={{ animationDuration: '6s' }} />
              Multi-Agent Campus Investigation Platform
            </div>
            <h1 className="font-display text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight leading-[1.08]">
              The Lost &amp; Found{' '}
              <span className="bg-gradient-to-r from-[#3B82F6] to-[#06B6D4] bg-clip-text text-transparent">
                Detective
              </span>
            </h1>
            <p className="text-xl sm:text-2xl font-medium text-[#3B82F6] dark:text-[#06B6D4]">
              Lost Something? Let AI Find It.
            </p>
            <p className="text-base sm:text-lg text-slate-600 dark:text-slate-300 max-w-2xl leading-relaxed">
              Seven specialized AI agents analyze item photographs, decode natural descriptions, discover high-confidence
              matches, verify rightful ownership privately, and coordinate safe campus handovers from loss to recovery.
            </p>
            <div className="flex flex-wrap items-center gap-4 pt-2">
              <button
                onClick={() => navigate(user ? '/dashboard' : '/auth?mode=register')}
                className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-gradient-to-r from-[#3B82F6] to-[#06B6D4] text-white font-semibold shadow-lg shadow-blue-500/30 hover:scale-[1.01] transition"
              >
                Get Started <ArrowRight className="w-4 h-4" />
              </button>
              <Link
                to="/auth?mode=login"
                className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl border border-slate-300 dark:border-blue-400/30 font-semibold hover:bg-white/60 dark:hover:bg-[#172554]/60 transition"
              >
                Demo Evaluator Login
              </Link>
            </div>
          </div>

          {/* Animated Detective Scanner Visual */}
          <div className="lg:col-span-5">
            <div className="relative rounded-2xl p-6 bg-[#101A30] text-white border border-blue-500/30 shadow-2xl overflow-hidden">
              <div className="absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-transparent via-[#06B6D4] to-transparent animate-scan-line" />
              <div className="flex items-center justify-between mb-4">
                <span className="text-xs font-mono uppercase tracking-widest text-[#06B6D4]">
                  Case File #LFD-2026
                </span>
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-[#22C55E]/20 text-[#22C55E] border border-[#22C55E]/40">
                  7 Agents Active
                </span>
              </div>
              <div className="space-y-3">
                {[
                  { agent: 'Vision Detective', task: 'Extracted colour tone, clasp geometry & sticker hash', pct: '94%' },
                  { agent: 'Description Analysis', task: 'Mapped synonyms: wallet ↔ billfold / cardholder', pct: '89%' },
                  { agent: 'Smart Matching', task: 'Weighted heuristic fusion across 6 evidence signals', pct: '91%' },
                  { agent: 'Ownership Verification', task: 'Generated 3 non-leading private security questions', pct: 'Locked' },
                ].map((row, idx) => (
                  <div
                    key={idx}
                    className="p-3 rounded-xl bg-[#172554]/70 border border-blue-400/20 flex items-center justify-between gap-3"
                  >
                    <div>
                      <div className="text-xs font-semibold text-[#06B6D4]">{row.agent}</div>
                      <div className="text-xs text-slate-300">{row.task}</div>
                    </div>
                    <span className="font-mono text-xs font-bold px-2 py-1 rounded bg-white/10">{row.pct}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Live / Sample Statistics */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 -mt-8 relative z-10">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          {[
            { label: 'Items Reported', value: showcase?.stats.items_reported ?? 11, accent: 'text-[#3B82F6]' },
            { label: 'Matches Discovered', value: showcase?.stats.matches_discovered ?? 5, accent: 'text-[#06B6D4]' },
            { label: 'Belongings Recovered', value: showcase?.stats.belongings_recovered ?? 1, accent: 'text-[#22C55E]' },
          ].map((st) => (
            <div key={st.label} className="glass-card rounded-2xl p-6 text-center">
              <div className={`font-display text-3xl font-bold ${st.accent}`}>{st.value}</div>
              <div className="text-sm font-medium text-slate-600 dark:text-slate-300 mt-1">{st.label}</div>
              <div className="text-[11px] text-slate-400 mt-0.5">Includes seeded sample hackathon cases</div>
            </div>
          ))}
        </div>
      </section>

      {/* How It Works */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-16">
        <div className="text-center max-w-2xl mx-auto mb-10">
          <h2 className="font-display text-3xl font-bold">How the Digital Detective Works</h2>
          <p className="text-slate-600 dark:text-slate-300 mt-2">
            Every lost or found submission initiates an autonomous 7-stage investigation pipeline.
          </p>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {[
            { icon: SearchCode, title: '1. Multimodal Vision', desc: 'Vision Detective Agent extracts colours, objects, brands, and visual hashes from photos.' },
            { icon: Sparkles, title: '2. Smart Matching', desc: 'Weighted ranking blends visual, semantic description, features, location, and time signals.' },
            { icon: ShieldCheck, title: '3. Private Verification', desc: 'Generates hidden-detail questions without ever exposing answers or ID numbers.' },
            { icon: Route, title: '4. Safe Handover', desc: 'Coordinates public campus security spots with dual confirmation from owner and finder.' },
          ].map((step) => {
            const Icon = step.icon;
            return (
              <div key={step.title} className="glass-card rounded-2xl p-6 hover:border-[#3B82F6]/50 transition">
                <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-[#3B82F6]/20 to-[#06B6D4]/20 border border-[#3B82F6]/30 flex items-center justify-center mb-4">
                  <Icon className="w-5 h-5 text-[#3B82F6] dark:text-[#06B6D4]" />
                </div>
                <h3 className="font-semibold text-base mb-1.5">{step.title}</h3>
                <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">{step.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Interactive AI Matching Demonstration */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 pb-16">
        <div className="glass-card rounded-2xl p-6 sm:p-8 border-[#3B82F6]/30">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
            <div>
              <span className="text-xs font-mono uppercase tracking-wider text-[#06B6D4] font-semibold">
                Interactive AI Matching Demonstration (Sample Scenarios)
              </span>
              <h2 className="font-display text-2xl font-bold mt-1">Inspect How Confidence Bands Are Computed</h2>
            </div>
            <div className="flex flex-wrap gap-2">
              {(
                [
                  ['wallet', 'Black Wallet'],
                  ['bag', 'Laptop Bag + Sticker'],
                  ['bottle', 'Water Bottle (Weak)'],
                ] as const
              ).map(([key, label]) => (
                <button
                  key={key}
                  onClick={() => setDemoTab(key)}
                  className={`px-3.5 py-2 rounded-xl text-xs font-semibold transition ${
                    demoTab === key
                      ? 'bg-[#3B82F6] text-white'
                      : 'bg-slate-200/70 dark:bg-[#172554] text-slate-700 dark:text-slate-200'
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          <div className="grid lg:grid-cols-12 gap-6 items-center">
            <div className="lg:col-span-5 space-y-3">
              <div className="p-4 rounded-xl bg-slate-100 dark:bg-[#172554]/60 border border-slate-200 dark:border-blue-500/20">
                <div className="text-[11px] uppercase font-bold text-[#EF4444]">Lost Report</div>
                <div className="font-semibold text-sm mt-0.5">{activeDemo.lost}</div>
              </div>
              <div className="p-4 rounded-xl bg-slate-100 dark:bg-[#172554]/60 border border-slate-200 dark:border-blue-500/20">
                <div className="text-[11px] uppercase font-bold text-[#22C55E]">Found Report</div>
                <div className="font-semibold text-sm mt-0.5">{activeDemo.found}</div>
              </div>
            </div>

            <div className="lg:col-span-7 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-sm font-semibold">Weighted Heuristic Score</span>
                <span className="font-mono text-lg font-bold text-[#06B6D4]">
                  {activeDemo.overall}% — {activeDemo.band}
                </span>
              </div>
              {[
                ['Visual Similarity (30%)', activeDemo.visual],
                ['Description Similarity (25%)', activeDemo.description],
                ['Distinguishing Features (20%)', activeDemo.features],
              ].map(([lbl, val]) => (
                <div key={String(lbl)}>
                  <div className="flex justify-between text-xs mb-1">
                    <span>{lbl}</span>
                    <span className="font-mono font-semibold">{val}%</span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-[#3B82F6] to-[#06B6D4] transition-all duration-500"
                      style={{ width: `${val}%` }}
                    />
                  </div>
                </div>
              ))}
              <p className="text-xs text-slate-600 dark:text-slate-300 pt-1">
                <strong>AI Reasoning:</strong> {activeDemo.reason} <em>(Preliminary ranking band; ownership still verified separately.)</em>
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Main Features & Privacy */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 pb-16">
        <div className="grid md:grid-cols-3 gap-5">
          {[
            { icon: Cpu, title: '7-Agent Orchestrator', text: 'Vision, Description, Matching, Duplicate Detection, Ownership Verification, Notification, and Recovery agents collaborate with full audit logs.' },
            { icon: Lock, title: 'Zero-Leak Privacy Rules', text: 'ID numbers, phone numbers, and confidential verification answers are encrypted and never leaked publicly.' },
            { icon: BellRing, title: 'Smart Deduplicated Alerts', text: 'Students and finders get real-time status updates without repetitive alert spam.' },
          ].map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="glass-card rounded-2xl p-6">
                <Icon className="w-6 h-6 text-[#06B6D4] mb-3" />
                <h3 className="font-semibold text-base mb-1">{f.title}</h3>
                <p className="text-sm text-slate-600 dark:text-slate-300">{f.text}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Clearly Labelled Sample Testimonials */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 pb-20">
        <div className="flex items-center justify-between mb-6">
          <h2 className="font-display text-2xl font-bold">Campus Voices</h2>
          <span className="text-xs px-2.5 py-1 rounded-full bg-amber-500/15 text-amber-600 dark:text-amber-300 border border-amber-500/30 font-semibold">
            Sample Illustrative Testimonials
          </span>
        </div>
        <div className="grid md:grid-cols-3 gap-5">
          {[
            {
              quote: 'I lost my black wallet near the library before finals. The Vision Detective matched the stitching within seconds and verified my transit pass safely.',
              author: 'Sample Student — Computer Science',
            },
            {
              quote: 'As a finder, I loved that I did not have to post sensitive card numbers publicly or share my phone number to return a found wallet.',
              author: 'Sample Finder — Campus Library Volunteer',
            },
            {
              quote: 'High-risk Identity Cards automatically pause for admin manual review, preventing accidental mis-handovers.',
              author: 'Sample Campus Security Administrator',
            },
          ].map((t, i) => (
            <div key={i} className="glass-card rounded-2xl p-6 flex flex-col justify-between">
              <p className="text-sm text-slate-700 dark:text-slate-200 italic">"{t.quote}"</p>
              <div className="mt-4 pt-3 border-t border-slate-200 dark:border-blue-500/20 flex items-center gap-2 text-xs font-semibold text-[#3B82F6] dark:text-[#06B6D4]">
                <CheckCircle2 className="w-4 h-4" />
                {t.author}
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
};
