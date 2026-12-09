import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { UploadCloud, X, ShieldAlert, PackageCheck, Loader2 } from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';
import { ITEM_CATEGORIES } from '../types';

export const ReportFoundPage: React.FC = () => {
  const navigate = useNavigate();
  const { pushToast } = useToast();

  const [form, setForm] = useState({
    item_name: '',
    category: 'Wallets and Purses',
    description: '',
    colour: '',
    brand: '',
    distinguishing_features: '',
    found_date: new Date().toISOString().slice(0, 10),
    found_time: '12:30',
    location: '',
    safe_handover_location: 'Campus Security Desk (Main Gate)',
    additional_notes: '',
    confidential_details: '',
  });
  const [files, setFiles] = useState<Array<{ file: File; preview: string }>>([]);
  const [submitting, setSubmitting] = useState(false);

  const handleFiles = (e: React.ChangeEvent<HTMLInputElement>) => {
    const chosen = Array.from(e.target.files || []);
    if (files.length + chosen.length > 5) {
      pushToast('Maximum 5 photographs allowed per report.', 'warning');
      return;
    }
    const valid = chosen.filter((f) => ['image/jpeg', 'image/png', 'image/webp'].includes(f.type) && f.size <= 5 * 1024 * 1024);
    if (valid.length !== chosen.length) {
      pushToast('Some files skipped: only JPG, PNG, or WEBP under 5 MB are accepted.', 'warning');
    }
    setFiles((prev) => [...prev, ...valid.map((file) => ({ file, preview: URL.createObjectURL(file) }))]);
  };

  const removeFile = (idx: number) => {
    setFiles((prev) => {
      URL.revokeObjectURL(prev[idx].preview);
      return prev.filter((_, i) => i !== idx);
    });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      let image_urls: string[] = [];
      if (files.length > 0) {
        const fd = new FormData();
        files.forEach((f) => fd.append('files', f.file));
        const up = await api.post('/ai/uploads', fd, { headers: { 'Content-Type': 'multipart/form-data' } });
        image_urls = up.data.image_urls;
      }

      const res = await api.post('/found-items', { ...form, image_urls });
      const reportId = res.data.report.found_item_id;
      const matchCount = res.data.matches_discovered || 0;
      pushToast(
        `Found report ${reportId} logged! AI Detective discovered ${matchCount} potential lost-item match(es).`,
        'success'
      );
      navigate(`/investigation/${reportId}`);
    } catch (err: any) {
      pushToast(err.response?.data?.detail || 'Failed to submit found item report.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div>
        <h1 className="font-display text-2xl sm:text-3xl font-bold">Report a Found Item</h1>
        <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
          Help reunite campus belongings safely without exposing sensitive document numbers or personal information.
        </p>
      </div>

      <div className="p-4 rounded-2xl bg-amber-500/10 border border-amber-500/30 flex items-start gap-3 text-xs text-amber-800 dark:text-amber-200">
        <ShieldAlert className="w-5 h-5 text-[#F59E0B] shrink-0 mt-0.5" />
        <div>
          <strong>Privacy Protection Notice:</strong> Do NOT photograph or type sensitive ID card numbers, bank card
          digits, or personal addresses printed on found wallets or identity cards.
        </div>
      </div>

      <form onSubmit={handleSubmit} className="glass-card rounded-2xl p-6 sm:p-8 space-y-5">
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Item Name / Suggested Type *</label>
            <input
              required
              minLength={2}
              value={form.item_name}
              onChange={(e) => setForm({ ...form, item_name: e.target.value })}
              placeholder="e.g. Black Leather Wallet"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Item Category *</label>
            <select
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            >
              {ITEM_CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold mb-1">Public Description (No Sensitive Numbers) *</label>
          <textarea
            required
            minLength={5}
            rows={3}
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            placeholder="Describe exterior appearance, material, condition..."
            className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
          />
        </div>

        <div className="grid sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Colour *</label>
            <input
              required
              minLength={2}
              value={form.colour}
              onChange={(e) => setForm({ ...form, colour: e.target.value })}
              placeholder="e.g. Black"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Brand (if visible)</label>
            <input
              value={form.brand}
              onChange={(e) => setForm({ ...form, brand: e.target.value })}
              placeholder="e.g. Fossil / Not Visible"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Safe Handover Location *</label>
            <select
              value={form.safe_handover_location}
              onChange={(e) => setForm({ ...form, safe_handover_location: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            >
              <option>Campus Security Desk (Main Gate)</option>
              <option>Central Library Information Counter</option>
              <option>Student Union Reception Desk</option>
              <option>Administration Block Lost &amp; Found Office</option>
            </select>
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold mb-1">Distinguishing Features *</label>
          <input
            required
            minLength={2}
            value={form.distinguishing_features}
            onChange={(e) => setForm({ ...form, distinguishing_features: e.target.value })}
            placeholder="e.g. Tan bottom stitching, brass corner clip"
            className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
          />
        </div>

        <div className="grid sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Date Found *</label>
            <input
              type="date"
              required
              value={form.found_date}
              onChange={(e) => setForm({ ...form, found_date: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Approximate Time Found *</label>
            <input
              type="time"
              required
              value={form.found_time}
              onChange={(e) => setForm({ ...form, found_time: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Campus Location Found *</label>
            <input
              required
              minLength={2}
              value={form.location}
              onChange={(e) => setForm({ ...form, location: e.target.value })}
              placeholder="e.g. Central Library Print Kiosk"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
        </div>

        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Additional Notes</label>
            <input
              value={form.additional_notes}
              onChange={(e) => setForm({ ...form, additional_notes: e.target.value })}
              placeholder="e.g. Turned in to Library Desk"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Private Verification Clue (AI Only)</label>
            <input
              value={form.confidential_details}
              onChange={(e) => setForm({ ...form, confidential_details: e.target.value })}
              placeholder="e.g. Blue sticky note & transit pass inside (no numbers)"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold mb-2">Upload Photographs (up to 5)</label>
          <label className="flex flex-col items-center justify-center p-6 rounded-2xl border-2 border-dashed border-slate-300 dark:border-blue-500/40 hover:border-[#22C55E] cursor-pointer transition bg-slate-50/50 dark:bg-[#090F1D]/50">
            <UploadCloud className="w-7 h-7 text-[#22C55E] mb-1.5" />
            <span className="text-xs font-medium">Attach clear non-sensitive photos ({files.length}/5)</span>
            <input type="file" multiple accept="image/jpeg,image/png,image/webp" onChange={handleFiles} className="hidden" />
          </label>
          {files.length > 0 && (
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mt-3">
              {files.map((f, idx) => (
                <div key={idx} className="relative rounded-xl overflow-hidden border border-slate-300 dark:border-blue-500/30 h-24">
                  <img src={f.preview} alt="Preview" className="w-full h-full object-cover" />
                  <button
                    type="button"
                    onClick={() => removeFile(idx)}
                    aria-label="Remove image"
                    className="absolute top-1 right-1 p-1 rounded-full bg-black/70 text-white hover:bg-red-600"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="w-full py-3.5 rounded-xl bg-[#22C55E] hover:bg-emerald-600 text-white font-semibold text-sm shadow-lg shadow-emerald-500/20 flex items-center justify-center gap-2 disabled:opacity-60"
        >
          {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <PackageCheck className="w-4 h-4" />}
          {submitting ? 'Analyzing Photo & Scanning Lost Reports...' : 'Submit Found Report & Run AI Matching'}
        </button>
      </form>
    </div>
  );
};
