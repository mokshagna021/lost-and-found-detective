import React, { useEffect, useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  SearchCode,
  Sparkles,
  FilePlus2,
  PackageCheck,
  ShieldCheck,
  Bell,
  Route,
  SlidersHorizontal,
  LogOut,
  Sun,
  Moon,
  Menu,
  X,
  Cpu,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { api } from '../services/api';
import { DetectiveLogo } from './DetectiveLogo';

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [aiMode, setAiMode] = useState<string>('demo_heuristic');

  useEffect(() => {
    let active = true;
    const loadMeta = async () => {
      try {
        const [stRes, ntfRes] = await Promise.all([api.get('/ai/status'), api.get('/notifications')]);
        if (!active) return;
        setAiMode(stRes.data.ai_mode);
        setUnreadCount(ntfRes.data.unread_count || 0);
      } catch {
        // ignore background poll errors
      }
    };
    loadMeta();
    const timer = setInterval(loadMeta, 25000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  const navItems = [
    { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard, roles: ['student', 'finder', 'admin'] },
    { to: '/report-lost', label: 'Report Lost Item', icon: FilePlus2, roles: ['student', 'admin'] },
    { to: '/report-found', label: 'Report Found Item', icon: PackageCheck, roles: ['finder', 'admin'] },
    { to: '/investigation', label: 'AI Investigation', icon: SearchCode, roles: ['student', 'finder', 'admin'] },
    { to: '/matches', label: 'Smart Matches', icon: Sparkles, roles: ['student', 'finder', 'admin'] },
    { to: '/verification', label: 'Ownership Verify', icon: ShieldCheck, roles: ['student', 'finder', 'admin'] },
    { to: '/recovery', label: 'Recovery Tracking', icon: Route, roles: ['student', 'finder', 'admin'] },
    { to: '/notifications', label: 'Notifications', icon: Bell, badge: unreadCount, roles: ['student', 'finder', 'admin'] },
    { to: '/admin', label: 'Admin Control', icon: SlidersHorizontal, roles: ['admin'] },
  ].filter((item) => !user || item.roles.includes(user.role));

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  return (
    <div className="min-h-screen flex bg-[#F5F7FB] dark:bg-[#090F1D] text-[#101A30] dark:text-slate-100">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:px-4 focus:py-2 focus:rounded-xl focus:bg-[#3B82F6] focus:text-white focus:text-xs focus:font-semibold"
      >
        Skip to main content
      </a>
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/60 backdrop-blur-sm lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed lg:static inset-y-0 left-0 z-40 w-68 w-64 shrink-0 flex flex-col bg-[#101A30] text-slate-200 border-r border-blue-500/20 transition-transform duration-200 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="h-16 px-4 flex items-center justify-between border-b border-blue-500/20">
          <Link to="/" className="flex items-center">
            <DetectiveLogo size={34} />
          </Link>
          <button
            onClick={() => setSidebarOpen(false)}
            className="lg:hidden p-1.5 rounded-lg hover:bg-white/10"
            aria-label="Close menu"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav aria-label="Primary navigation" className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center justify-between px-3 py-2.5 rounded-xl text-sm font-medium transition-all ${
                    isActive
                      ? 'bg-gradient-to-r from-[#3B82F6] to-[#06B6D4] text-white shadow-md shadow-blue-500/25'
                      : 'text-slate-300 hover:bg-[#172554]/80 hover:text-white'
                  }`
                }
              >
                <span className="flex items-center gap-3">
                  <Icon className="w-4 h-4 shrink-0" />
                  {item.label}
                </span>
                {item.badge ? (
                  <span className="px-2 py-0.5 text-[11px] font-bold rounded-full bg-[#EF4444] text-white">
                    {item.badge}
                  </span>
                ) : null}
              </NavLink>
            );
          })}
        </nav>

        <div className="p-3 border-t border-blue-500/20 space-y-2">
          <div className="px-3 py-2 rounded-xl bg-[#172554]/60 border border-blue-400/20 text-xs">
            <div className="font-semibold text-white truncate">{user?.name}</div>
            <div className="text-slate-400 truncate">{user?.email}</div>
            <span className="inline-block mt-1 px-2 py-0.5 rounded bg-[#06B6D4]/20 text-[#06B6D4] uppercase tracking-wider text-[10px] font-bold">
              {user?.role}
            </span>
          </div>
          <button
            onClick={handleLogout}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl text-xs font-semibold text-red-300 hover:bg-red-500/15 border border-red-500/20 transition"
          >
            <LogOut className="w-4 h-4" /> Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 sticky top-0 z-20 px-4 lg:px-8 flex items-center justify-between bg-white/85 dark:bg-[#101A30]/85 backdrop-blur-md border-b border-slate-200 dark:border-blue-500/20">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-white/10"
              aria-label="Open navigation"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs font-medium px-3 py-1.5 rounded-full border border-slate-200 dark:border-blue-500/25 bg-slate-50 dark:bg-[#172554]/60">
              <Cpu className="w-3.5 h-3.5 text-[#06B6D4]" />
              <span>
                {aiMode === 'gemini' ? 'Live Gemini Multimodal AI' : 'Demo Heuristic AI Mode (No API Key)'}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <Link
              to="/notifications"
              className="relative p-2 rounded-xl border border-slate-200 dark:border-blue-500/20 hover:bg-slate-100 dark:hover:bg-white/10 transition"
              aria-label="Notifications"
            >
              <Bell className="w-4 h-4" />
              {unreadCount > 0 && (
                <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-[#EF4444] text-white text-[10px] font-bold flex items-center justify-center">
                  {unreadCount}
                </span>
              )}
            </Link>
            <button
              onClick={toggleTheme}
              className="p-2 rounded-xl border border-slate-200 dark:border-blue-500/20 hover:bg-slate-100 dark:hover:bg-white/10 transition"
              aria-label="Toggle dark or light theme"
            >
              {theme === 'dark' ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-[#172554]" />}
            </button>
          </div>
        </header>

        <main id="main-content" className="flex-1 p-4 lg:p-8 detective-grid-bg overflow-x-hidden">
          <div className="max-w-7xl mx-auto">{children}</div>
        </main>
      </div>
    </div>
  );
};
