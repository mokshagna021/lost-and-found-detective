import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bell, CheckCheck, CircleDot } from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';
import { NotificationRecord } from '../types';

const NOTIFICATION_CATEGORIES = [
  'All',
  'New potential match',
  'Match confidence updated',
  'Verification request',
  'Verification result',
  'Finder response',
  'Handover scheduled',
  'Item successfully recovered',
];

export const NotificationsPage: React.FC = () => {
  const { pushToast } = useToast();
  const [items, setItems] = useState<NotificationRecord[]>([]);
  const [category, setCategory] = useState('All');
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.get('/notifications', { params: { category } });
      setItems(res.data.notifications || []);
    } catch {
      pushToast('Failed to load notifications.', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [category]);

  const markRead = async (id: string) => {
    await api.post(`/notifications/${id}/read`);
    setItems((prev) => prev.map((n) => (n.notification_id === id ? { ...n, read_status: true } : n)));
  };

  const markAllRead = async () => {
    await api.post('/notifications/read-all');
    setItems((prev) => prev.map((n) => ({ ...n, read_status: true })));
    pushToast('All notifications marked as read.', 'success');
  };

  const linkForReport = (id: string) => {
    if (id.startsWith('VER-')) return `/verification/${id}`;
    if (id.startsWith('REC-')) return '/recovery';
    if (id.startsWith('MTH-')) return '/matches';
    return `/investigation/${id}`;
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold flex items-center gap-2">
            <Bell className="w-7 h-7 text-[#06B6D4]" /> Notifications Center
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-300 mt-0.5">
            Deduplicated alerts from Notification Agent for matches, verifications, and handovers.
          </p>
        </div>
        <button
          onClick={markAllRead}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#3B82F6] text-white text-xs font-semibold self-start"
        >
          <CheckCheck className="w-4 h-4" /> Mark All Read
        </button>
      </div>

      <div className="flex flex-wrap gap-2">
        {NOTIFICATION_CATEGORIES.map((c) => (
          <button
            key={c}
            onClick={() => setCategory(c)}
            className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition ${
              category === c
                ? 'bg-[#3B82F6] text-white'
                : 'glass-card text-slate-600 dark:text-slate-300'
            }`}
          >
            {c}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="h-48 glass-card rounded-2xl animate-pulse" />
      ) : items.length === 0 ? (
        <div className="glass-card rounded-2xl p-10 text-center text-sm text-slate-500">
          No notifications in this category.
        </div>
      ) : (
        <div className="space-y-3">
          {items.map((n) => (
            <div
              key={n.notification_id}
              className={`glass-card rounded-2xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${
                !n.read_status ? 'border-l-4 border-l-[#06B6D4]' : 'opacity-80'
              }`}
            >
              <div className="space-y-1">
                <div className="flex items-center gap-2 text-xs">
                  {!n.read_status && <CircleDot className="w-3.5 h-3.5 text-[#06B6D4]" />}
                  <span className="font-semibold text-[#06B6D4]">{n.notification_type}</span>
                  <span className="text-slate-400">&bull; {new Date(n.created_at).toLocaleString()}</span>
                </div>
                <p className="text-sm">{n.message}</p>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <Link
                  to={linkForReport(n.related_report_id)}
                  className="px-3 py-1.5 rounded-xl bg-slate-200 dark:bg-[#172554] text-xs font-semibold"
                >
                  Inspect Case
                </Link>
                {!n.read_status && (
                  <button
                    onClick={() => markRead(n.notification_id)}
                    className="px-3 py-1.5 rounded-xl border border-slate-300 dark:border-blue-500/30 text-xs font-semibold"
                  >
                    Mark Read
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
