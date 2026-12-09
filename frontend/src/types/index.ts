export type UserRole = 'student' | 'finder' | 'admin';

export interface User {
  user_id: string;
  name: string;
  email: string;
  role: UserRole;
  created_at: string;
  account_status: 'active' | 'suspended';
}

export const ITEM_CATEGORIES = [
  'Electronics',
  'Identity Cards',
  'Wallets and Purses',
  'Books and Notebooks',
  'Bags',
  'Clothing',
  'Jewellery',
  'Keys',
  'Accessories',
  'Other',
] as const;

export interface LostItem {
  lost_item_id: string;
  user_id: string;
  item_name: string;
  category: string;
  description: string;
  brand: string;
  colour: string;
  distinguishing_features: string;
  image_urls: string[];
  lost_date: string;
  lost_time: string;
  location: string;
  additional_info: string;
  contact_preference: string;
  status: string;
  is_demo?: boolean;
  created_at: string;
}

export interface FoundItem {
  found_item_id: string;
  finder_id: string;
  item_name: string;
  category: string;
  description: string;
  colour: string;
  brand: string;
  distinguishing_features: string;
  image_urls: string[];
  found_date: string;
  found_time: string;
  location: string;
  safe_handover_location: string;
  additional_notes: string;
  status: string;
  is_demo?: boolean;
  created_at: string;
}

export interface MatchRecord {
  match_id: string;
  lost_item_id: string;
  found_item_id: string;
  visual_similarity: number;
  description_similarity: number;
  distinguishing_feature_score: number;
  location_score: number;
  time_score: number;
  category_score: number;
  overall_score: number;
  confidence_band: string;
  reasoning: string[];
  ai_mode: string;
  status: string;
  created_at: string;
  lost_item?: LostItem | null;
  found_item?: FoundItem | null;
  candidate_report?: LostItem | FoundItem | null;
  verification_id?: string | null;
  verification_status?: string | null;
  recovery_id?: string | null;
  recovery_status?: string | null;
}

export interface InvestigationTimelineStep {
  step: number;
  title: string;
  status: 'completed' | 'pending';
  agent: string;
  timestamp: string;
  detail: string;
}

export interface InvestigationRecord {
  report_id: string;
  report_type: 'lost' | 'found';
  vision_analysis: {
    primary_object: string;
    predicted_category: string;
    visible_colours: string[];
    identified_brand: string;
    visual_characteristics: string[];
    distinguishing_features: string[];
    structured_visual_description: string;
    confidence_note: string;
    ai_mode: string;
  };
  description_analysis: {
    keywords: string[];
    item_characteristics: string[];
    synonyms: string[];
    normalized_summary: string;
    conflicting_claims: string[];
    ai_mode: string;
  };
  duplicate_candidates: Array<{
    duplicate_report_id: string;
    duplicate_item_name: string;
    similarity_score: number;
    recommendation: string;
  }>;
  timeline: InvestigationTimelineStep[];
  match_ids: string[];
  ai_mode: string;
  updated_at: string;
  report?: LostItem | FoundItem;
}

export interface VerificationRecord {
  verification_id: string;
  match_id: string;
  lost_item_id: string;
  found_item_id: string;
  claimant_id: string;
  questions: Array<{ question_id: string; question: string }>;
  claimant_responses: Array<{ question_id: string; answer: string }>;
  verification_score: number;
  verification_status: string;
  high_risk: boolean;
  flagged_reasons: string[];
  reviewed_by?: string | null;
  reviewer_notes?: string;
  created_at: string;
  item_name?: string;
  category?: string;
  match_score?: number;
}

export interface NotificationRecord {
  notification_id: string;
  recipient_id: string;
  notification_type: string;
  message: string;
  related_report_id: string;
  read_status: boolean;
  created_at: string;
}

export interface RecoveryRecord {
  recovery_id: string;
  match_id: string;
  lost_item_id: string;
  found_item_id: string;
  handover_location: string;
  proposed_time: string;
  notes: string;
  owner_confirmation: boolean;
  finder_confirmation: boolean;
  admin_approved: boolean;
  recovery_status: string;
  dispute_reason?: string;
  resolution_notes?: string;
  created_at: string;
  completed_at?: string | null;
  lost_item?: LostItem | null;
  found_item?: FoundItem | null;
  match_score?: number | null;
  verification_status?: string | null;
  suggested_locations?: string[];
}
