import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ShieldCheck, SearchCode, Loader2 } from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';
import { ITEM_CATEGORIES } from '../types';
import {
  ImageUploadDropzone,
  UploadedPreviewFile,
  VisionAutoFillSuggestion,
} from '../components/ImageUploadDropzone';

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
            <label htmlFor="lost-name" className="block text-xs font-semibold mb-1">Item Name *</label>
            <input
              id="lost-name"
              required
              minLength={2}
              value={form.item_name}
              onChange={(e) => setForm({ ...form, item_name: e.target.value })}
              placeholder="e.g. Black Leather Bifold Wallet"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label htmlFor="lost-category" className="block text-xs font-semibold mb-1">Item Category *</label>
            <select
              id="lost-category"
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
          <label htmlFor="lost-description" className="block text-xs font-semibold mb-1">Detailed Description *</label>
          <textarea
            id="lost-description"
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
            <label htmlFor="lost-brand" className="block text-xs font-semibold mb-1">Brand</label>
            <input
              id="lost-brand"
              value={form.brand}
              onChange={(e) => setForm({ ...form, brand: e.target.value })}
              placeholder="e.g. Fossil, Apple, Unknown"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label htmlFor="lost-colour" className="block text-xs font-semibold mb-1">Primary Colour *</label>
            <input
              id="lost-colour"
              required
              minLength={2}
              value={form.colour}
              onChange={(e) => setForm({ ...form, colour: e.target.value })}
              placeholder="e.g. Black, Navy Blue"
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label htmlFor="lost-contact" className="block text-xs font-semibold mb-1">Contact Preference</label>
            <select
              id="lost-contact"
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
          <label htmlFor="lost-features" className="block text-xs font-semibold mb-1">Distinguishing Features *</label>
          <input
            id="lost-features"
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
            <label htmlFor="lost-date" className="block text-xs font-semibold mb-1">Date Lost *</label>
            <input
              id="lost-date"
              type="date"
              required
              value={form.lost_date}
              onChange={(e) => setForm({ ...form, lost_date: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label htmlFor="lost-time" className="block text-xs font-semibold mb-1">Approximate Time Lost *</label>
            <input
              id="lost-time"
              type="time"
              required
              value={form.lost_time}
              onChange={(e) => setForm({ ...form, lost_time: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
            />
          </div>
          <div>
            <label htmlFor="lost-location" className="block text-xs font-semibold mb-1">Last Known Location *</label>
            <input
              id="lost-location"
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
          <label htmlFor="lost-additional" className="block text-xs font-semibold mb-1">Additional Information</label>
          <input
            id="lost-additional"
            value={form.additional_info}
            onChange={(e) => setForm({ ...form, additional_info: e.target.value })}
            placeholder="Any helpful context about when/where you noticed it missing"
            className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
          />
        </div>

        <div className="p-4 rounded-xl bg-[#06B6D4]/10 border border-[#06B6D4]/30">
          <label htmlFor="lost-clues" className="flex items-center gap-1.5 text-xs font-bold text-[#06B6D4] mb-1">
            <ShieldCheck className="w-4 h-4" /> Confidential Ownership Clues (Never Shown Publicly)
          </label>
          <input
            id="lost-clues"
            value={form.confidential_clues}
            onChange={(e) => setForm({ ...form, confidential_clues: e.target.value })}
            placeholder="Hidden sticker, inner lining colour, or non-sensitive contents for AI Ownership Verification"
            className="w-full px-3.5 py-2.5 rounded-xl bg-white dark:bg-[#090F1D] border border-slate-300 dark:border-blue-500/30 text-sm"
          />
        </div>

        <ImageUploadDropzone
          id="lost-photos-upload"
          files={files}
          onFilesChange={setFiles}
          onVisionSuggestion={applyVisionSuggestion}
          accentColor="blue"
          promptText="Click to attach item photographs"
        />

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
