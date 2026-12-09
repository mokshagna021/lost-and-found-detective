import React from 'react';

interface DetectiveLogoProps {
  size?: number;
  showText?: boolean;
}

export const DetectiveLogo: React.FC<DetectiveLogoProps> = ({ size = 38, showText = true }) => {
  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <svg
        width={size}
        height={size}
        viewBox="0 0 48 48"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="shrink-0 drop-shadow-[0_0_10px_rgba(6,182,212,0.45)]"
      >
        <defs>
          <linearGradient id="lfdGrad" x1="6" y1="6" x2="42" y2="42" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#3B82F6" />
            <stop offset="100%" stopColor="#06B6D4" />
          </linearGradient>
        </defs>
        <rect x="2" y="2" width="44" height="44" rx="12" fill="#101A30" stroke="url(#lfdGrad)" strokeWidth="2" />
        {/* Lost-item tag / badge inside the lens */}
        <path
          d="M16 15.5C16 14.12 17.12 13 18.5 13H23.2C23.86 13 24.5 13.26 24.97 13.73L28.77 17.53C29.75 18.51 29.75 20.09 28.77 21.07L24.07 25.77C23.09 26.75 21.51 26.75 20.53 25.77L16.73 21.97C16.26 21.5 16 20.86 16 20.2V15.5Z"
          fill="rgba(6,182,212,0.22)"
          stroke="#06B6D4"
          strokeWidth="1.6"
        />
        <circle cx="19.5" cy="16.5" r="1.4" fill="#3B82F6" />
        {/* Magnifying glass ring & handle */}
        <circle cx="22.5" cy="20.5" r="11" stroke="url(#lfdGrad)" strokeWidth="2.6" />
        <path d="M30.5 28.5L39 37" stroke="url(#lfdGrad)" strokeWidth="3.6" strokeLinecap="round" />
        {/* AI Spark */}
        <path d="M35 10L36 12.8L38.8 13.8L36 14.8L35 17.6L34 14.8L31.2 13.8L34 12.8L35 10Z" fill="#06B6D4" />
      </svg>
      {showText && (
        <div className="leading-tight">
          <div className="font-display font-bold tracking-tight text-sm sm:text-base text-slate-900 dark:text-white">
            Lost &amp; Found <span className="text-[#06B6D4]">Detective</span>
          </div>
          <div className="text-[10px] uppercase tracking-widest text-slate-500 dark:text-slate-400 font-medium">
            AI Case Unit
          </div>
        </div>
      )}
    </div>
  );
};
