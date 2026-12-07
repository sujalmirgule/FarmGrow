// Hand-written mirrors of backend/models/schemas.py — keep in sync.

export type Role = "farmer" | "trader" | "storage_manager" | "admin";

export interface Me {
  id: string;
  email: string | null;
  full_name: string | null;
  phone: string | null;
  role: Role | null;
  language: "en" | "mr";
  status: string;
  district_id: number | null;
  onboarded: boolean;
  trader_verification: "pending" | "verified" | "rejected" | "invalid" | "inactive" | "unable_to_verify" | null;
  trader_verification_note: string | null;
  trader_gstin_format_valid: boolean | null;
  trader_verification_provider: string | null;
  trader_verification_checked_at: string | null;
  trader_gstin: string | null;
  is_demo: boolean;
  details: Record<string, string | number | string[] | null>;
}

export interface Runtime { mode: string; persistent_accounts: boolean; groq_configured: boolean; today: string; poll_seconds: number; notice: string }
export interface Connection { id: string; buyer_id: string; buyer_name: string; requester_id: string; requester_name: string; recipient_id: string; message: string; status: string; created_at: string }
export interface Review { id: string; transaction_id: string; author_id: string; author_name: string; subject_id: string; rating: number; comment: string; created_at: string }
export interface BusinessInput { name:string;category:'Restaurant'|'Institutional buyer'|'Retail buyer'|'Wholesaler';location:string;description:string;crop_ids:number[];photos:string[] }
export interface Buyer extends BusinessInput { id: string; owner_id: string; verification:string; average_rating: number | null; review_count: number; connection: Connection | null; reviews: Review[] }
export interface BookingChange {start_date:string;end_date:string;qty_kg:number;note:string}
export interface ThreadMessage {id:string;sender_id:string;sender_name:string;content:string;created_at:string}
export interface ChatInput {message:string;language:'en'|'mr'|'hi'}
export interface Transcript {text:string;language:string}
export interface PhotosInput {photos:string[]}
export interface ReferenceInput {crop_id:number;source_name:string;source_url:string;source_citation:string;maturity_indicators_en:string;maturity_indicators_mr?:string|null;storage_temp_c_min?:number|null;storage_temp_c_max?:number|null;storage_rh_min?:number|null;storage_rh_max?:number|null;storage_life_days_min?:number|null;storage_life_days_max?:number|null}
export interface AssistantDraft {
  kind: "requirement" | "offer";
  payload: Record<string, string | number | boolean | null>;
  summary: string[];
  status: "pending" | "submitted" | "discarded";
  result_id: string | null;
}
export interface AssistantMeta { tools: string[]; drafts: AssistantDraft[] }
export interface AssistantMessage { id: string; role: "user" | "assistant"; content: string; created_at: string; meta: AssistantMeta | null }

export interface SellStoreIn {
  qty_qtl: number; price_now_per_qtl: number; assumed_future_price_per_qtl: number; storage_months: number;
  storage_rate_per_qtl_month?: number | null; storage_rate_per_tonne_month?: number | null;
  transport_cost: number; handling_cost: number; wastage_pct: number;
}
export interface SellStoreOut {
  inputs: SellStoreIn; sell_now_gross: number; sell_now_net: number; stored_qty_after_wastage_qtl: number; wastage_qty_qtl: number;
  store_gross: number; storage_cost: number; store_net: number; difference: number; breakeven_future_price_per_qtl: number | null;
  verdict: "store_estimated_better" | "sell_now_estimated_better" | "equal"; labels: string[];
}

export interface District { id: number; code: string; name_en: string; name_mr: string }
export interface Market { id: number; name_en: string; name_mr: string; district_id: number }
export interface Crop { id: number; code: string; name_en: string; name_mr: string; category: string }
export interface Reference { districts: District[]; markets: Market[]; crops: Crop[] }

export interface CropReference {
  id: string;
  crop_id: number;
  variety: string | null;
  crop_duration_days_min: number | null;
  crop_duration_days_max: number | null;
  maturity_indicators_en: string | null;
  maturity_indicators_mr: string | null;
  handling_notes: string | null;
  storage_temp_c_min: number | null;
  storage_temp_c_max: number | null;
  storage_rh_min: number | null;
  storage_rh_max: number | null;
  storage_life_days_min: number | null;
  storage_life_days_max: number | null;
  source_name: string;
  source_url: string | null;
  source_citation: string;
  reliability: string;
  last_reviewed_at: string | null;
  status: "draft" | "verified" | "retired";
  version: number;
  verified_at: string | null;
}

export interface MaturityEstimate {
  available: boolean; estimated_from: string | null; estimated_to: string | null; explanation: string;
  source_name: string | null; source_url: string | null; source_citation: string | null;
  reliability: string | null; last_reviewed_at: string | null;
}

export interface MediaAsset {
  id: string;
  entity_type: "declaration" | "listing" | "facility";
  entity_id: string;
  secure_url: string;
  format: string;
  bytes: number;
  width: number | null;
  height: number | null;
  created_at: string;
}

export interface Declaration {
  id: string;
  farmer_id: string;
  farmer_name: string | null;
  crop_id: number;
  variety: string | null;
  sowing_date: string | null;
  area_acres: number | null;
  expected_qty_kg: number;
  expected_from: string;
  expected_to: string;
  expected_grade: string | null;
  district_id: number;
  status: string;
  visible_to_buyers: boolean;
  is_demo: boolean;
  created_at: string;
  images: MediaAsset[];
}

export interface Listing {
  photos?: string[];
  id: string;
  farmer_id: string;
  farmer_name: string | null;
  declaration_id: string | null;
  crop_id: number;
  variety: string | null;
  grade: string | null;
  total_qty_kg: number;
  committed_qty_kg: number;
  available_qty_kg: number;
  asking_price_per_qtl: number | null;
  negotiable: boolean;
  available_from: string;
  available_to: string | null;
  district_id: number;
  pickup_location: string | null;
  status: string;
  is_demo: boolean;
  created_at: string;
  images: MediaAsset[];
}

export interface Requirement {
  price_min_per_qtl?: number | null;
  price_max_per_qtl?: number | null;
  id: string;
  trader_id: string;
  trader_name: string | null;
  crop_id: number;
  variety: string | null;
  grade: string | null;
  required_qty_kg: number;
  min_contribution_kg: number | null;
  target_price_per_qtl: number | null;
  price_negotiable: boolean;
  delivery_district_id: number;
  delivery_from: string;
  delivery_to: string;
  allow_collective: boolean;
  notes: string | null;
  status: string;
  is_demo: boolean;
  created_at: string;
  contracted_qty_kg: number;
  pool_committed_qty_kg: number;
  pool_interested_qty_kg: number;
  pool_id: string | null;
}

export interface Match {
  kind: "listing" | "declaration" | "requirement";
  id: string;
  crop_id: number;
  counterparty_name: string | null;
  district_id: number;
  qty_kg: number;
  price_per_qtl: number | null;
  date_from: string;
  date_to: string | null;
  grade: string | null;
  variety: string | null;
  score: number;
  breakdown: Record<string, number>;
  is_demo: boolean;
  images: MediaAsset[];
}

export interface Revision {
  id: string;
  revision_no: number;
  proposed_by: string;
  qty_kg: number;
  price_per_qtl: number;
  delivery_date: string | null;
  message: string | null;
  created_at: string;
}

export interface Offer {
  id: string;
  listing_id: string;
  requirement_id: string | null;
  farmer_id: string;
  trader_id: string;
  farmer_name: string | null;
  trader_name: string | null;
  crop_id: number;
  status: string;
  current_revision: number;
  last_actor_id: string;
  expires_at: string | null;
  created_at: string;
  updated_at: string;
  latest: Revision | null;
  revisions: Revision[];
  can_respond: boolean;
  listing_images: MediaAsset[];
}

export interface Deal {
  id: string;
  source_type: "offer" | "pool";
  offer_id: string | null;
  contribution_id: string | null;
  requirement_id: string | null;
  listing_id: string | null;
  farmer_id: string;
  trader_id: string;
  farmer_name: string | null;
  trader_name: string | null;
  farmer_phone: string | null;
  trader_phone: string | null;
  crop_id: number;
  qty_kg: number;
  price_per_qtl: number;
  delivery_date: string | null;
  status: string;
  created_at: string;
}

export interface Contribution {
  id: string;
  pool_id: string;
  farmer_id: string;
  farmer_name: string | null;
  farmer_district_id: number | null;
  listing_id: string | null;
  qty_kg: number;
  status: "interested" | "invited" | "committed" | "confirmed" | "withdrawn" | "declined";
  interested_at: string;
  committed_at: string | null;
  note: string | null;
}

export interface Pool {
  id: string;
  requirement_id: string;
  target_qty_kg: number;
  min_contribution_kg: number | null;
  commit_deadline: string | null;
  status: string;
  committed_qty_kg: number;
  interested_qty_kg: number;
  contributor_count: number;
  requirement: Requirement | null;
  contributions: Contribution[];
  my_contribution: Contribution | null;
}

export interface Capacity {
  capacity_kg: number;
  occupied_kg: number;
  reserved_kg: number;
  available_kg: number;
  pending_kg: number;
}

export interface Chamber {
  id: string;
  facility_id: string;
  name: string;
  capacity_kg: number;
  temp_c_min: number | null;
  temp_c_max: number | null;
  status: string;
  capacity: Capacity | null;
}

export interface Facility {
  photos?: string[];
  supported_crop_ids?: number[];
  id: string;
  manager_id: string;
  manager_name: string | null;
  name: string;
  address: string;
  state: string;
  city: string;
  village: string;
  pincode: string;
  latitude: number;
  longitude: number;
  google_maps_url: string;
  district_id: number;
  facility_type: string;
  contact_phone: string | null;
  description: string | null;
  rate_per_tonne_month: number;
  min_duration_days: number;
  status: string;
  review_note: string | null;
  is_demo: boolean;
  created_at: string;
  capacity: Capacity | null;
  chambers: Chamber[];
  images: MediaAsset[];
}

export interface Booking {
  suggested_change?: BookingChange | null;
  id: string;
  facility_id: string;
  facility_name: string | null;
  facility_address: string | null;
  facility_contact_phone: string | null;
  facility_latitude: number | null;
  facility_longitude: number | null;
  facility_google_maps_url: string | null;
  chamber_id: string;
  chamber_name: string | null;
  requester_id: string;
  requester_name: string | null;
  requester_phone: string | null;
  crop_id: number;
  qty_kg: number;
  received_qty_kg: number;
  start_date: string;
  end_date: string;
  rate_per_tonne_month: number;
  estimated_cost: number;
  status: string;
  requester_note: string | null;
  decision_note: string | null;
  decided_at: string | null;
  is_demo: boolean;
  created_at: string;
}

export interface StorageLife {
  status: "within_reference_conditions" | "outside_reference_conditions" | "no_verified_reference";
  earliest_end: string | null;
  latest_end: string | null;
  reference_temp_c_min: number | null;
  reference_temp_c_max: number | null;
  reference_rh_min: number | null;
  reference_rh_max: number | null;
  source_name: string | null;
  source_citation: string | null;
  latest_condition: string | null;
}

export interface Lot {
  id: string;
  booking_id: string;
  chamber_id: string;
  chamber_name: string | null;
  facility_id: string | null;
  crop_id: number;
  lot_code: string;
  received_qty_kg: number;
  current_qty_kg: number;
  received_on: string;
  intake_condition: string;
  recorded_temp_c: number | null;
  recorded_rh: number | null;
  status: string;
  owner_name: string | null;
  last_inspected_on: string | null;
  storage_life: StorageLife | null;
  is_demo: boolean;
}

export interface Alert {
  id: string;
  facility_id: string;
  lot_id: string | null;
  booking_id: string | null;
  type: string;
  severity: "info" | "warning" | "critical";
  params: Record<string, string | number | null>;
  resolved_at: string | null;
  created_at: string;
}

export interface ManagerDashboard {
  facilities: Facility[];
  pending_bookings: number;
  active_lots: number;
  open_alerts: number;
}

export interface AppNotification {
  id: string;
  type: string;
  params: Record<string, string | number | null>;
  link_path: string | null;
  read_at: string | null;
  created_at: string;
}
export interface NotificationList { items: AppNotification[]; unread: number }

export interface AdminUser {
  id: string;
  email: string | null;
  full_name: string | null;
  phone: string | null;
  role: Role | null;
  status: string;
  district_id: number | null;
  created_at: string;
  trader_verification: string | null;
  business_name: string | null;
  gstin: string | null;
  apmc_license_no: string | null;
  trader_gstin_format_valid: boolean | null;
  trader_verification_provider: string | null;
  trader_verification_checked_at: string | null;
}

export interface AdminOverview {
  users_by_role: Record<string, number>;
  pending_traders: number;
  pending_facilities: number;
  open_requirements: number;
  active_listings: number;
  deals: number;
  draft_references: number;
}

export interface Dashboard { counts: Record<string, number> }
export interface Ok { ok: boolean }
