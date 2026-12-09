import React, { useState } from 'react';
import { UploadCloud, X, Sparkles, Loader2 } from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';

export interface UploadedPreviewFile {
  file: File;
  preview: string;
}

export interface VisionAutoFillSuggestion {
  primary_object: string;
  predicted_category: string;
  visible_colours: string[];
  identified_brand: string;
  distinguishing_features: string[];
  structured_visual_description: string;
  ai_mode: string;
}

interface ImageUploadDropzoneProps {
  id?: string;
  files: UploadedPreviewFile[];
  onFilesChange: React.Dispatch<React.SetStateAction<UploadedPreviewFile[]>>;
  onVisionSuggestion?: (suggestion: VisionAutoFillSuggestion) => void;
  accentColor?: 'blue' | 'green';
  promptText?: string;
}

export const ImageUploadDropzone: React.FC<ImageUploadDropzoneProps> = ({
  id = 'item-photos-input',
  files,
  onFilesChange,
  onVisionSuggestion,
  accentColor = 'blue',
  promptText = 'Click to attach item photographs',
}) => {
  const { pushToast } = useToast();
  const [analyzing, setAnalyzing] = useState(false);

  const handleFiles = (e: React.ChangeEvent<HTMLInputElement>) => {
    const chosen = Array.from(e.target.files || []);
    if (files.length + chosen.length > 5) {
      pushToast('Maximum 5 photographs allowed per report.', 'warning');
      return;
    }
    const valid = chosen.filter(
      (f) => ['image/jpeg', 'image/png', 'image/webp'].includes(f.type) && f.size <= 5 * 1024 * 1024
    );
    if (valid.length !== chosen.length) {
      pushToast('Some files skipped: only JPG, PNG, or WEBP under 5 MB are accepted.', 'warning');
    }
    onFilesChange((prev) => [...prev, ...valid.map((file) => ({ file, preview: URL.createObjectURL(file) }))]);
  };

  const removeFile = (idx: number) => {
    onFilesChange((prev) => {
      URL.revokeObjectURL(prev[idx].preview);
      return prev.filter((_, i) => i !== idx);
    });
  };

  const runVisionPreview = async () => {
    if (!files.length || !onVisionSuggestion) return;
    setAnalyzing(true);
    try {
      const fd = new FormData();
      fd.append('file', files[0].file);
      const res = await api.post('/ai/analyze-preview', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      onVisionSuggestion(res.data.vision);
      pushToast(`AI Vision analyzed photo (${res.data.vision.ai_mode}). Suggested fields populated!`, 'success');
    } catch {
      pushToast('Could not analyze photo preview.', 'error');
    } finally {
      setAnalyzing(false);
    }
  };

  const iconColor = accentColor === 'green' ? 'text-[#22C55E]' : 'text-[#3B82F6]';
  const hoverBorder = accentColor === 'green' ? 'hover:border-[#22C55E]' : 'hover:border-[#06B6D4]';

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
        <label htmlFor={id} className="block text-xs font-semibold">
          Upload Photographs (up to 5, JPG/PNG/WEBP, max 5 MB)
        </label>
        {files.length > 0 && onVisionSuggestion && (
          <button
            type="button"
            onClick={runVisionPreview}
            disabled={analyzing}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#3B82F6]/15 text-[#3B82F6] dark:text-[#06B6D4] border border-[#3B82F6]/30 text-xs font-semibold hover:bg-[#3B82F6]/25 disabled:opacity-50"
          >
            {analyzing ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
            {analyzing ? 'Scanning Photo...' : 'Auto-Detect Fields with Gemini Vision'}
          </button>
        )}
      </div>

      <label
        htmlFor={id}
        className={`flex flex-col items-center justify-center p-6 rounded-2xl border-2 border-dashed border-slate-300 dark:border-blue-500/40 ${hoverBorder} cursor-pointer transition bg-slate-50/50 dark:bg-[#090F1D]/50 focus-within:ring-2 focus-within:ring-[#3B82F6]`}
      >
        <UploadCloud className={`w-7 h-7 ${iconColor} mb-1.5`} aria-hidden="true" />
        <span className="text-xs font-medium">
          {promptText} ({files.length}/5)
        </span>
        <input
          id={id}
          type="file"
          multiple
          accept="image/jpeg,image/png,image/webp"
          onChange={handleFiles}
          className="sr-only"
        />
      </label>

      {files.length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mt-3">
          {files.map((f, idx) => (
            <div key={idx} className="relative rounded-xl overflow-hidden border border-slate-300 dark:border-blue-500/30 h-24">
              <img src={f.preview} alt={`Uploaded item preview ${idx + 1}`} className="w-full h-full object-cover" />
              <button
                type="button"
                onClick={() => removeFile(idx)}
                aria-label={`Remove image ${idx + 1}`}
                className="absolute top-1 right-1 p-1 rounded-full bg-black/70 text-white hover:bg-red-600 focus:outline-none focus:ring-2 focus:ring-white"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
