import React from 'react';

const BADGE_MAP: Array<[string, string]> = [
  ['RECOVERED', 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-300 border-emerald-500/30'],
  ['Verification Passed', 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-300 border-emerald-500/30'],
  ['VERIFIED', 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-300 border-emerald-500/30'],
  ['High Confidence', 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-300 border-emerald-500/30'],
  ['HANDOVER SCHEDULED', 'bg-cyan-500/15 text-cyan-700 dark:text-cyan-300 border-cyan-500/30'],
  ['MATCH FOUND', 'bg-blue-500/15 text-blue-700 dark:text-blue-300 border-blue-500/30'],
  ['Medium Confidence', 'bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/30'],
  ['VERIFICATION PENDING', 'bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/30'],
  ['Manual Review Required', 'bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/30'],
  ['Additional Information Required', 'bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/30'],
  ['DISPUTED', 'bg-red-500/15 text-red-600 dark:text-red-300 border-red-500/30'],
  ['Verification Rejected', 'bg-red-500/15 text-red-600 dark:text-red-300 border-red-500/30'],
  ['Low Confidence', 'bg-red-500/15 text-red-600 dark:text-red-300 border-red-500/30'],
  ['suspicious', 'bg-red-500/15 text-red-600 dark:text-red-300 border-red-500/30'],
];

export const StatusBadge: React.FC<{ value: string }> = ({ value }) => {
  const matched = BADGE_MAP.find(([prefix]) => value?.toLowerCase().includes(prefix.toLowerCase()));
  const cls =
    matched?.[1] ||
    'bg-slate-500/15 text-slate-700 dark:text-slate-300 border-slate-400/30';

  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${cls}`}>
      {value}
    </span>
  );
};
