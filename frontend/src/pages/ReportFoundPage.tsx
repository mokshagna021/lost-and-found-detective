import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ShieldAlert, PackageCheck, Loader2 } from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';
import { ITEM_CATEGORIES } from '../types';
import {
  ImageUploadDropzone,
  UploadedPreviewFile,
  VisionAutoFillSuggestion,
} from '../components/ImageUploadDropzone';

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
  const [files, setFiles] = useState<UploadedPreviewFile[]>([]);
  const [submitting, setSubmitting] = useState(false);

  const applyVisionSuggestion = (v: VisionAutoFillSuggestion) => {
    setForm((prev) => ({
      ...prev,
      item_name: prev.item_name || v.primary_object,
      category: ITEM_CATEGORIES.includes(v.predicted_category as (typeof ITEM_CATEGORIES)[number])
        ? v.predicted_category
        : prev.category,
      colour: prev.colour || v.visible_colours[0] || '',
      brand: prev.brand || (v.identified_brand !== 'Not Visible' ? v.identified_brand : ''),
      distinguishing_features: prev.distinguishing_features || v.distinguishing_features.join(', '),
      description: prev.description || v.structured_visual_description,
    }));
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

      <div
        role="note"
        className="p-4 rounded-2xl bg-amber-500/10 border border-amber-500/30 flex items-start gap-3 text-xs text-amber-800 dark:text-amber-200"
      >
        <ShieldAlert className="w-5 h-5 text-[#F59E0B] shrink-0 mt-0.5" aria-hidden="true" />
        <div>
          <strong>Privacy Protection Notice:</strong> Do NOT photograph or type sensitive ID card numbers, bank card
          digits, or personal addresses printed on found wallets or identity cards.
        </div>
      </div>

      <form onSubmit={handleSubmit} className="glass-card rounded-2xl p-6 sm:p-8 space-y-5">
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label htmlFor="found-name" className="block text-xs font-semibold mb-1">Item Name / Suggested Type *</label>
            <input
              id="found-name"
              required
              minLength={2}
              value={form.item_name}
              onChange={(e) => setForm({ ...form, item_name: e.target.value })}
              placeholder="e.g. Black Leather Wallet"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label htmlFor="found-category" className="block text-xs font-semibold mb-1">Item Category *</label>
            <select
              id="found-category"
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
          <label htmlFor="found-description" className="block text-xs font-semibold mb-1">
            Public Description (No Sensitive Numbers) *
          </label>
          <textarea
            id="found-description"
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
            <label htmlFor="found-colour" className="block text-xs font-semibold mb-1">Colour *</label>
            <input
              id="found-colour"
              required
              minLength={2}
              value={form.colour}
              onChange={(e) => setForm({ ...form, colour: e.target.value })}
              placeholder="e.g. Black"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label htmlFor="found-brand" className="block text-xs font-semibold mb-1">Brand (if visible)</label>
            <input
              id="found-brand"
              value={form.brand}
              onChange={(e) => setForm({ ...form, brand: e.target.value })}
              placeholder="e.g. Fossil / Not Visible"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label htmlFor="found-handover" className="block text-xs font-semibold mb-1">Safe Handover Location *</label>
            <select
              id="found-handover"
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
          <label htmlFor="found-features" className="block text-xs font-semibold mb-1">Distinguishing Features *</label>
          <input
            id="found-features"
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
            <label htmlFor="found-date" className="block text-xs font-semibold mb-1">Date Found *</label>
            <input
              id="found-date"
              type="date"
              required
              value={form.found_date}
              onChange={(e) => setForm({ ...form, found_date: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label htmlFor="found-time" className="block text-xs font-semibold mb-1">Approximate Time Found *</label>
            <input
              id="found-time"
              type="time"
              required
              value={form.found_time}
              onChange={(e) => setForm({ ...form, found_time: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label htmlFor="found-location" className="block text-xs font-semibold mb-1">Campus Location Found *</label>
            <input
              id="found-location"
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
            <label htmlFor="found-notes" className="block text-xs font-semibold mb-1">Additional Notes</label>
            <input
              id="found-notes"
              value={form.additional_notes}
              onChange={(e) => setForm({ ...form, additional_notes: e.target.value })}
              placeholder="e.g. Turned in to Library Desk"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label htmlFor="found-clues" className="block text-xs font-semibold mb-1">Private Verification Clue (AI Only)</label>
            <input
              id="found-clues"
              value={form.confidential_details}
              onChange={(e) => setForm({ ...form, confidential_details: e.target.value })}
              placeholder="e.g. Blue sticky note & transit pass inside (no numbers)"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
        </div>

        <ImageUploadDropzone
          id="found-photos-upload"
          files={files}
          onFilesChange={setFiles}
          onVisionSuggestion={applyVisionSuggestion}
          accentColor="green"
          promptText="Attach clear non-sensitive photos"
        />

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
