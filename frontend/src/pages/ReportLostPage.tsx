import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { UploadCloud, X, ShieldCheck, SearchCode, Loader2 } from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';
import { ITEM_CATEGORIES } from '../types';

export const ReportLostPage: React.FC = () => {
  const navigate = useNavigate();
  const { pushToast } = useToast();

  const [form, setForm] = useState({
    item_name: '',
    category: 'Wallets and Purses',
    description: '',
    brand: '',
    colour: '',
    distinguishing_features: '',
    lost_date: new Date().toISOString().slice(0, 10),
    lost_time: '12:00',
    location: '',
    additional_info: '',
    contact_preference: 'In-App Platform Messaging',
    confidential_clues: '',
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

      const res = await api.post('/lost-items', { ...form, image_urls });
      const reportId = res.data.report.lost_item_id;
      const matchCount = res.data.matches_discovered || 0;
      pushToast(
        `Report ${reportId} submitted! AI Detective analyzed your item and found ${matchCount} candidate match(es).`,
        'success'
      );
      navigate(`/investigation/${reportId}`);
    } catch (err: any) {
      pushToast(err.response?.data?.detail || 'Failed to submit lost item report.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div>
        <h1 className="font-display text-2xl sm:text-3xl font-bold">Report a Lost Belonging</h1>
        <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
          Submit detailed evidence and up to 5 photos. Our 7-agent AI Detective immediately launches an investigation.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="glass-card rounded-2xl p-6 sm:p-8 space-y-5">
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Item Name *</label>
            <input
              required
              minLength={2}
              value={form.item_name}
              onChange={(e) => setForm({ ...form, item_name: e.target.value })}
              placeholder="e.g. Black Leather Bifold Wallet"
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
          <label className="block text-xs font-semibold mb-1">Detailed Description *</label>
          <textarea
            required
            minLength={5}
            rows={3}
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            placeholder="Material, shape, pockets, contents type (never include full ID/card numbers)..."
            className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
          />
        </div>

        <div className="grid sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Brand</label>
            <input
              value={form.brand}
              onChange={(e) => setForm({ ...form, brand: e.target.value })}
              placeholder="e.g. Fossil, Apple, Unknown"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Primary Colour *</label>
            <input
              required
              minLength={2}
              value={form.colour}
              onChange={(e) => setForm({ ...form, colour: e.target.value })}
              placeholder="e.g. Black, Navy Blue"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Contact Preference</label>
            <select
              value={form.contact_preference}
              onChange={(e) => setForm({ ...form, contact_preference: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            >
              <option>In-App Platform Messaging</option>
              <option>Campus Security Desk Notification</option>
              <option>Email Alert Only</option>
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
            placeholder="e.g. Tan bottom stitching, brass corner clip, robotics sticker"
            className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
          />
        </div>

        <div className="grid sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Date Lost *</label>
            <input
              type="date"
              required
              value={form.lost_date}
              onChange={(e) => setForm({ ...form, lost_date: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Approximate Time Lost *</label>
            <input
              type="time"
              required
              value={form.lost_time}
              onChange={(e) => setForm({ ...form, lost_time: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Last Known Location *</label>
            <input
              required
              minLength={2}
              value={form.location}
              onChange={(e) => setForm({ ...form, location: e.target.value })}
              placeholder="e.g. Central Library 2nd Floor"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold mb-1">Additional Information</label>
          <input
            value={form.additional_info}
            onChange={(e) => setForm({ ...form, additional_info: e.target.value })}
            placeholder="Any helpful context about when/where you noticed it missing"
            className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
          />
        </div>

        <div className="p-4 rounded-xl bg-[#06B6D4]/10 border border-[#06B6D4]/30">
          <label className="flex items-center gap-1.5 text-xs font-bold text-[#06B6D4] mb-1">
            <ShieldCheck className="w-4 h-4" /> Confidential Ownership Clues (Never Shown Publicly)
          </label>
          <input
            value={form.confidential_clues}
            onChange={(e) => setForm({ ...form, confidential_clues: e.target.value })}
            placeholder="Hidden sticker, inner lining colour, or non-sensitive contents for AI Ownership Verification"
            className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
          />
        </div>

        {/* Upload up to 5 photos */}
        <div>
          <label className="block text-xs font-semibold mb-2">Upload Photographs (up to 5, JPG/PNG/WEBP, max 5 MB)</label>
          <label className="flex flex-col items-center justify-center p-6 rounded-2xl border-2 border-dashed border-slate-300 dark:border-blue-500/40 hover:border-[#06B6D4] cursor-pointer transition bg-slate-50/50 dark:bg-[#090F1D]/50">
            <UploadCloud className="w-7 h-7 text-[#3B82F6] mb-1.5" />
            <span className="text-xs font-medium">Click to attach item photographs ({files.length}/5)</span>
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
          className="w-full py-3.5 rounded-xl bg-gradient-to-r from-[#3B82F6] to-[#06B6D4] text-white font-semibold text-sm shadow-lg shadow-blue-500/25 flex items-center justify-center gap-2 disabled:opacity-60"
        >
          {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <SearchCode className="w-4 h-4" />}
          {submitting ? 'Running Multi-Agent AI Investigation...' : 'Submit Lost Report & Launch AI Detective'}
        </button>
      </form>
    </div>
  );
};
