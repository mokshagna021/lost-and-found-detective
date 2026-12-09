import React, { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { ShieldAlert, Sparkles, ArrowLeft, KeyRound, UserPlus, LogIn } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { api } from '../services/api';
import { DetectiveLogo } from '../components/DetectiveLogo';

export const AuthPage: React.FC = () => {
  const [params] = useSearchParams();
  const initialMode = params.get('mode') === 'register' ? 'register' : 'login';
  const [mode, setMode] = useState<'login' | 'register' | 'forgot'>(initialMode);
  const [roleTab, setRoleTab] = useState<'student' | 'finder' | 'admin'>('student');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [resetToken, setResetToken] = useState('');
  const [issuedToken, setIssuedToken] = useState<string | null>(null);
  const [newPassword, setNewPassword] = useState('');
  const [busy, setBusy] = useState(false);

  const { login, register } = useAuth();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      if (mode === 'login') {
        const u = await login(email, password);
        pushToast(`Welcome back, ${u.name}!`, 'success');
        navigate(u.role === 'admin' ? '/admin' : '/dashboard');
      } else if (mode === 'register') {
        if (roleTab === 'admin') {
          pushToast('Administrator registration is disabled publicly.', 'error');
          return;
        }
        const u = await register(name, email, password, roleTab);
        pushToast(`Account created as ${u.role}.`, 'success');
        navigate('/dashboard');
      } else {
        if (!issuedToken) {
          const res = await api.post('/auth/forgot-password', { email });
          setIssuedToken(res.data.demo_reset_token || 'CHECK_EMAIL');
          pushToast(res.data.message, 'info');
        } else {
          await api.post('/auth/reset-password', {
            email,
            reset_token: resetToken,
            new_password: newPassword,
          });
          pushToast('Password reset successful. Sign in with your new password.', 'success');
          setMode('login');
          setIssuedToken(null);
        }
      }
    } catch (err: any) {
      pushToast(err.response?.data?.detail || 'Authentication failed. Check your inputs.', 'error');
    } finally {
      setBusy(false);
    }
  };

  const quickDemoLogin = async (demoEmail: string, demoPass: string) => {
    setBusy(true);
    try {
      const u = await login(demoEmail, demoPass);
      pushToast(`Signed in to Demo ${u.role.toUpperCase()} account.`, 'success');
      navigate(u.role === 'admin' ? '/admin' : '/dashboard');
    } catch (err: any) {
      pushToast(err.response?.data?.detail || 'Demo login failed.', 'error');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col justify-center items-center px-4 py-10 bg-[#F5F7FB] dark:bg-[#090F1D] detective-grid-bg">
      <div className="w-full max-w-md space-y-5">
        <div className="flex items-center justify-between">
          <Link to="/" className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 dark:text-slate-300 hover:text-[#3B82F6]">
            <ArrowLeft className="w-4 h-4" /> Back to Home
          </Link>
          <DetectiveLogo size={32} showText={false} />
        </div>

        <div className="glass-card rounded-2xl p-6 sm:p-8 shadow-xl">
          <div className="text-center mb-6">
            <h1 className="font-display text-2xl font-bold">
              {mode === 'login' ? 'Sign In to Case Portal' : mode === 'register' ? 'Create Campus Account' : 'Reset Password'}
            </h1>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Role-based secure session with encrypted verification handling
            </p>
          </div>

          {mode !== 'forgot' && (
            <div className="grid grid-cols-2 gap-2 p-1 rounded-xl bg-slate-200/70 dark:bg-[#172554]/60 mb-5">
              <button
                type="button"
                onClick={() => setMode('login')}
                className={`py-2 rounded-lg text-xs font-semibold flex items-center justify-center gap-1.5 transition ${
                  mode === 'login' ? 'bg-[#3B82F6] text-white shadow' : 'text-slate-600 dark:text-slate-300'
                }`}
              >
                <LogIn className="w-3.5 h-3.5" /> Login
              </button>
              <button
                type="button"
                onClick={() => {
                  setMode('register');
                  if (roleTab === 'admin') setRoleTab('student');
                }}
                className={`py-2 rounded-lg text-xs font-semibold flex items-center justify-center gap-1.5 transition ${
                  mode === 'register' ? 'bg-[#3B82F6] text-white shadow' : 'text-slate-600 dark:text-slate-300'
                }`}
              >
                <UserPlus className="w-3.5 h-3.5" /> Register
              </button>
            </div>
          )}

          {/* Role selector */}
          {mode !== 'forgot' && (
            <div className="mb-4">
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-2">
                {mode === 'register' ? 'Register As (Public Roles)' : 'Account Portal'}
              </label>
              <div className={`grid ${mode === 'login' ? 'grid-cols-3' : 'grid-cols-2'} gap-2`}>
                {(['student', 'finder', ...(mode === 'login' ? ['admin'] : [])] as Array<'student' | 'finder' | 'admin'>).map(
                  (r) => (
                    <button
                      key={r}
                      type="button"
                      onClick={() => setRoleTab(r)}
                      className={`py-2 px-2 rounded-xl text-xs font-semibold capitalize border transition ${
                        roleTab === r
                          ? 'border-[#06B6D4] bg-[#06B6D4]/15 text-[#06B6D4]'
                          : 'border-slate-200 dark:border-blue-500/20 text-slate-600 dark:text-slate-300'
                      }`}
                    >
                      {r}
                    </button>
                  )
                )}
              </div>
              {mode === 'register' && (
                <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-1.5 flex items-center gap-1">
                  <ShieldAlert className="w-3.5 h-3.5 text-amber-500" />
                  Administrator accounts are provisioned internally and never open for public signup.
                </p>
              )}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'register' && (
              <div>
                <label htmlFor="auth-name" className="block text-xs font-semibold mb-1">Full Name</label>
                <input
                  id="auth-name"
                  type="text"
                  required
                  minLength={2}
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Alex Rivera"
                  className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm focus:outline-none focus:ring-2 focus:ring-[#3B82F6]"
                />
              </div>
            )}

            <div>
              <label htmlFor="auth-email" className="block text-xs font-semibold mb-1">Campus Email</label>
              <input
                id="auth-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@campus.edu"
                className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm focus:outline-none focus:ring-2 focus:ring-[#3B82F6]"
              />
            </div>

            {mode !== 'forgot' && (
              <div>
                <label htmlFor="auth-password" className="block text-xs font-semibold mb-1">Password</label>
                <input
                  id="auth-password"
                  type="password"
                  required
                  minLength={6}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm focus:outline-none focus:ring-2 focus:ring-[#3B82F6]"
                />
              </div>
            )}

            {mode === 'forgot' && issuedToken && (
              <>
                <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs">
                  Demo Reset Token: <strong className="font-mono">{issuedToken}</strong>
                </div>
                <div>
                  <label htmlFor="auth-reset-token" className="block text-xs font-semibold mb-1">Reset Token</label>
                  <input
                    id="auth-reset-token"
                    type="text"
                    required
                    value={resetToken}
                    onChange={(e) => setResetToken(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
                  />
                </div>
                <div>
                  <label htmlFor="auth-new-password" className="block text-xs font-semibold mb-1">New Password</label>
                  <input
                    id="auth-new-password"
                    type="password"
                    required
                    minLength={6}
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
                  />
                </div>
              </>
            )}

            <button
              type="submit"
              disabled={busy}
              className="w-full py-2.5 rounded-xl bg-gradient-to-r from-[#3B82F6] to-[#06B6D4] text-white font-semibold text-sm shadow-md shadow-blue-500/25 hover:opacity-95 disabled:opacity-50"
            >
              {busy
                ? 'Processing...'
                : mode === 'login'
                ? 'Sign In'
                : mode === 'register'
                ? `Register as ${roleTab === 'finder' ? 'Finder' : 'Student'}`
                : issuedToken
                ? 'Confirm Password Reset'
                : 'Send Reset Token'}
            </button>
          </form>

          <div className="mt-4 text-center">
            {mode === 'login' ? (
              <button
                type="button"
                onClick={() => setMode('forgot')}
                className="inline-flex items-center gap-1 text-xs font-medium text-[#3B82F6] dark:text-[#06B6D4] hover:underline"
              >
                <KeyRound className="w-3.5 h-3.5" /> Forgot password?
              </button>
            ) : mode === 'forgot' ? (
              <button
                type="button"
                onClick={() => {
                  setMode('login');
                  setIssuedToken(null);
                }}
                className="text-xs font-medium text-[#3B82F6] hover:underline"
              >
                Back to Sign In
              </button>
            ) : null}
          </div>
        </div>

        {/* Clearly Labelled Demo Evaluator Quick Logins */}
        <div className="glass-card rounded-2xl p-5 border-cyan-500/30">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[#06B6D4] mb-3">
            <Sparkles className="w-4 h-4" /> Hackathon Evaluator Demo Accounts
          </div>
          <div className="grid grid-cols-3 gap-2">
            <button
              type="button"
              disabled={busy}
              onClick={() => quickDemoLogin('student@campus.demo', 'Detective123!')}
              className="p-2.5 rounded-xl bg-[#3B82F6]/15 hover:bg-[#3B82F6]/25 border border-[#3B82F6]/30 text-xs font-semibold text-center transition"
            >
              Demo Student
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => quickDemoLogin('finder@campus.demo', 'Detective123!')}
              className="p-2.5 rounded-xl bg-[#22C55E]/15 hover:bg-[#22C55E]/25 border border-[#22C55E]/30 text-xs font-semibold text-center transition"
            >
              Demo Finder
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => quickDemoLogin('admin@campus.demo', 'AdminDetective123!')}
              className="p-2.5 rounded-xl bg-amber-500/15 hover:bg-amber-500/25 border border-amber-500/30 text-xs font-semibold text-center transition"
            >
              Demo Admin
            </button>
          </div>
          <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-2">
            Sample accounts use synthetic non-personal campus personas for demonstration.
          </p>
        </div>
      </div>
    </div>
  );
};
