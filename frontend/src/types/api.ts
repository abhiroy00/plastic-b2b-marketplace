export type Role = 'customer' | 'seller' | 'super_admin';
export type PortalKey = 'customer' | 'seller' | 'admin';

export interface User {
  public_id: string;
  email: string;
  full_name: string;
  role: Role;
  portals: PortalKey[];
  email_verified: boolean;
}

export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    details: Record<string, string[]> | null;
    request_id?: string;
  };
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface Organization {
  id: string;
  name: string;
  org_type: 'customer' | 'seller';
  is_active: boolean;
  my_role: 'owner' | 'member' | null;
  created_at: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  full_name: string;
  role: 'customer' | 'seller';
  organization_name: string;
}

export interface ConfirmOtpRequest {
  code: string;
}

export interface PasswordResetRequestInput {
  email: string;
}

export interface PasswordResetConfirmInput {
  email: string;
  code: string;
  new_password: string;
}

export interface ChangePasswordRequest {
  current_password: string;
  new_password: string;
}

export interface UpdateMeRequest {
  full_name: string;
}

export interface Detail {
  detail: string;
}

export interface OrganizationProfile {
  gst_number: string;
  pan_number: string;
  contact_phone: string;
  contact_email: string;
  registered_address_line1: string;
  registered_address_line2: string;
  registered_city: string;
  registered_state: string;
  registered_postal_code: string;
  registered_country: string;
  billing_same_as_registered: boolean;
  billing_address_line1: string;
  billing_address_line2: string;
  billing_city: string;
  billing_state: string;
  billing_postal_code: string;
  billing_country: string;
  updated_at: string;
}

export interface AdminUser {
  public_id: string;
  email: string;
  full_name: string;
  role: 'customer' | 'seller';
  is_active: boolean;
  email_verified: boolean;
  created_at: string;
}

export type SellerVerificationStatus =
  | 'pending_submission'
  | 'under_review'
  | 'approved'
  | 'rejected'
  | 'resubmission_required'
  | 'suspended';

export type KycDocumentType = 'pan' | 'gst_certificate' | 'business_registration';

export type ScanStatus = 'pending' | 'clean' | 'infected' | 'failed' | 'skipped_dev';

export interface KycDocument {
  id: string;
  document_type: KycDocumentType;
  scan_status: ScanStatus;
  created_at: string;
  updated_at: string;
}

export interface SellerProfile {
  status: SellerVerificationStatus;
  submitted_at: string | null;
  reviewed_at: string | null;
  rejection_reason: string;
  suspended_reason: string;
  documents: KycDocument[];
  created_at: string;
  updated_at: string;
}

export interface AdminKycDocument extends KycDocument {
  download_url: string;
}

export interface AdminSellerProfile {
  organization_id: string;
  organization_name: string;
  status: SellerVerificationStatus;
  submitted_at: string | null;
  reviewed_at: string | null;
  reviewed_by_public_id: string;
  rejection_reason: string;
  suspended_at: string | null;
  suspended_reason: string;
  documents: AdminKycDocument[];
  created_at: string;
  updated_at: string;
}

// ---- Phase 4: catalog and inventory ----

export interface MaterialCategory {
  id: string;
  name: string;
  slug: string;
  description: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export type AttributeDataType = 'text' | 'number' | 'choice';

export interface MaterialAttribute {
  id: string;
  category: string | null;
  name: string;
  unit: string;
  data_type: AttributeDataType;
  choices: string[];
  is_active: boolean;
}

export interface MaterialSpecification {
  id: string;
  attribute: string;
  attribute_name: string;
  unit: string;
  value_text: string;
  value_number: string | null;
}

export interface MaterialGrade {
  id: string;
  category: string;
  category_name: string;
  name: string;
  code: string;
  description: string;
  tds_url: string | null;
  sds_url: string | null;
  is_active: boolean;
  specifications: MaterialSpecification[];
  created_at: string;
  updated_at: string;
}

export type ListingUnit = 'kg' | 'mt';
export type ListingStatus = 'pending_approval' | 'approved' | 'rejected';

export interface ListingBrowseItem {
  id: string;
  grade: string;
  grade_name: string;
  category_name: string;
  seller_organization_name: string;
  seller_profile_id: string;
  price_per_kg: string;
  display_unit: ListingUnit;
  moq_kg: string;
  packaging: string;
  lead_time_days: number;
  hsn_code: string;
  quantity_available_kg: string;
  created_at: string;
}

export interface SellerListing {
  id: string;
  grade: string;
  grade_name: string;
  price_per_kg: string;
  display_unit: ListingUnit;
  moq_kg: string;
  packaging: string;
  lead_time_days: number;
  hsn_code: string;
  status: ListingStatus;
  rejection_reason: string;
  reviewed_at: string | null;
  is_active: boolean;
  quantity_available_kg: string;
  reserved_kg: string;
  created_at: string;
  updated_at: string;
}

export interface AdminListing extends SellerListing {
  organization_id: string;
  organization_name: string;
  reviewed_by_public_id: string;
}

export interface CreateListingRequest {
  grade: string;
  price_per_kg: string;
  display_unit?: ListingUnit;
  moq_kg: string;
  packaging?: string;
  lead_time_days?: number;
  hsn_code?: string;
}

export type UpdateListingRequest = Partial<
  Pick<
    CreateListingRequest,
    'price_per_kg' | 'display_unit' | 'moq_kg' | 'packaging' | 'lead_time_days' | 'hsn_code'
  >
>;

export interface InventoryTransaction {
  id: string;
  transaction_type: 'restock' | 'adjustment';
  change_kg: string;
  balance_after_kg: string;
  note: string;
  created_at: string;
}

export interface ListingFilters {
  category?: string;
  grade?: string;
  min_price?: string;
  max_price?: string;
  state?: string;
  city?: string;
  attribute?: string;
  min_value?: string;
  max_value?: string;
  page?: number;
}

// ---- Phase 5: RFQ and Booking Mode A ----
// ---- Phase 6: Booking Mode B (customer-selected seller) adds booking_mode ----

export type RequirementStatus = 'submitted' | 'assigned' | 'accepted' | 'cancelled';
export type RequirementBookingMode = 'mode_a' | 'mode_b';

export interface Requirement {
  id: string;
  public_id: string;
  category: string;
  category_name: string;
  grade: string | null;
  grade_name: string;
  quantity_kg: string;
  target_price_per_kg: string | null;
  delivery_city: string;
  delivery_state: string;
  notes: string;
  status: RequirementStatus;
  booking_mode: RequirementBookingMode;
  cancelled_reason: string;
  created_at: string;
  updated_at: string;
}

export interface AdminRequirement extends Requirement {
  organization_id: string;
  organization_name: string;
  is_escalated: boolean;
  escalation_note: string;
}

export interface SubmitRequirementRequest {
  category?: string;
  grade?: string | null;
  quantity_kg: string;
  target_price_per_kg?: string | null;
  delivery_city?: string;
  delivery_state?: string;
  notes?: string;
  /** Booking Mode B: submit directly to this seller instead of admin assignment. */
  seller_profile?: string;
  /** Booking Mode B from the storefront: the public offer (listing) the customer picked. */
  listing?: string;
}

/** What a seller sees of a requirement - the customer's public ID only (D-05). */
export interface SellerFacingRequirement {
  id: string;
  public_id: string;
  customer_public_id: string;
  category_name: string;
  grade_name: string;
  quantity_kg: string;
  target_price_per_kg: string | null;
  delivery_city: string;
  delivery_state: string;
  notes: string;
  status: RequirementStatus;
  created_at: string;
}

export type AssignmentStatus = 'pending' | 'accepted' | 'rejected';

export interface AdminAssignment {
  id: string;
  requirement: string;
  requirement_public_id: string;
  seller_organization_id: string;
  seller_organization_name: string;
  status: AssignmentStatus;
  assigned_by_public_id: string;
  responded_at: string | null;
  rejection_reason: string;
  created_at: string;
}

export interface SellerAssignment {
  id: string;
  requirement: SellerFacingRequirement;
  status: AssignmentStatus;
  responded_at: string | null;
  rejection_reason: string;
  created_at: string;
}

/** Phase 13 (suggestion only, never auto-assigned): available_kg/meets_quantity
 * surface the existing eligible-seller selector's stock-sufficiency signal. */
export interface EligibleSeller {
  seller_profile_id: string;
  organization_id: string;
  organization_name: string;
  available_kg: string;
  meets_quantity: boolean;
}

// ---- Phase 7: Quotations ----

export type QuotationStatus =
  'submitted' | 'revision_requested' | 'shared' | 'approved' | 'rejected' | 'expired';

/** The seller's own view of their quotation - nothing withheld. */
export interface SellerQuotation {
  id: string;
  public_id: string;
  assignment: string;
  listing: string;
  requirement_id: string;
  requirement_public_id: string;
  version: number;
  status: QuotationStatus;
  price_per_kg: string;
  quantity_kg: string;
  delivery_terms: string;
  payment_terms: string;
  notes: string;
  revision_note: string;
  rejection_reason: string;
  shared_at: string | null;
  expires_at: string | null;
  responded_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface SubmitQuotationRequest {
  listing: string;
  price_per_kg: string;
  quantity_kg: string;
  delivery_terms?: string;
  payment_terms?: string;
  notes?: string;
}

/** Super Admin review view: full seller and customer organisation identity. */
export interface AdminQuotation {
  id: string;
  public_id: string;
  assignment: string;
  listing: string;
  requirement_id: string;
  requirement_public_id: string;
  customer_organization_name: string;
  seller_profile_id: string;
  seller_organization_name: string;
  version: number;
  status: QuotationStatus;
  price_per_kg: string;
  quantity_kg: string;
  delivery_terms: string;
  payment_terms: string;
  notes: string;
  revision_note: string;
  rejection_reason: string;
  shared_at: string | null;
  expires_at: string | null;
  responded_at: string | null;
  created_at: string;
  updated_at: string;
}

/** What the customer may see (D-06): the seller's public ID only. */
export interface CustomerQuotation {
  id: string;
  public_id: string;
  requirement_id: string;
  requirement_public_id: string;
  assignment_id: string;
  seller_public_id: string;
  price_per_kg: string;
  quantity_kg: string;
  delivery_terms: string;
  payment_terms: string;
  notes: string;
  status: QuotationStatus;
  shared_at: string | null;
  expires_at: string | null;
  responded_at: string | null;
  created_at: string;
}

// ---- Phase 8: Orders ----

export type OrderStatus =
  | 'confirmed'
  | 'payment_pending'
  | 'payment_failed'
  | 'processing'
  | 'dispatched'
  | 'in_transit'
  | 'delivered'
  | 'delivery_failed'
  | 'completed'
  | 'cancelled';

/** The customer's view of their own order (D-05): the seller's organisation
 * name is shown, never contact details. */
export interface CustomerOrder {
  id: string;
  order_public_id: string;
  seller_organization_name: string;
  listing_grade: string;
  quantity_kg: string;
  price_per_kg: string;
  total_amount: string;
  status: OrderStatus;
  payment_confirmed_at: string | null;
  cancelled_at: string | null;
  cancelled_reason: string;
  created_at: string;
  updated_at: string;
}

/** The seller's view of their own order (D-05): the customer's organisation
 * name is shown, never contact details. */
export interface SellerOrder {
  id: string;
  order_public_id: string;
  customer_organization_name: string;
  listing_grade: string;
  quantity_kg: string;
  price_per_kg: string;
  total_amount: string;
  status: OrderStatus;
  payment_confirmed_at: string | null;
  cancelled_at: string | null;
  cancelled_reason: string;
  created_at: string;
  updated_at: string;
}

/** Super Admin view: full identity of both parties. */
export interface AdminOrder {
  id: string;
  order_public_id: string;
  customer_organization_name: string;
  customer_public_id: string;
  seller_organization_name: string;
  seller_public_id: string;
  listing_grade: string;
  quantity_kg: string;
  price_per_kg: string;
  total_amount: string;
  status: OrderStatus;
  payment_confirmed_at: string | null;
  cancelled_at: string | null;
  cancelled_reason: string;
  created_at: string;
  updated_at: string;
}

// ---- Phase 9: Payments, invoices, payouts ----
// D-01: platform invoices. D-02: flat configurable GST (dev-phase placeholder,
// not real tax advice). D-03: platform collects via Razorpay, manual payout
// later. D-04: flat configurable platform-wide commission.

export type PaymentStatus = 'created' | 'paid' | 'failed';
export type SellerPayoutStatus = 'pending' | 'paid';

/** The customer's own view of a payment attempt - enough to drive the
 * Razorpay checkout, nothing admin-internal (D-05). */
export interface Payment {
  id: string;
  status: PaymentStatus;
  razorpay_order_id: string;
  amount: string;
  paid_at: string | null;
  failure_reason: string;
  created_at: string;
}

/** Super Admin view: full GST/commission breakdown. */
export interface AdminPayment {
  id: string;
  order_id: string;
  order_public_id: string;
  status: PaymentStatus;
  razorpay_order_id: string;
  razorpay_payment_id: string;
  amount: string;
  gst_percent: string;
  gst_amount: string;
  commission_percent: string;
  commission_amount: string;
  seller_net_amount: string;
  paid_at: string | null;
  failure_reason: string;
  created_at: string;
}

/** Super Admin payout queue (D-03: manual payout, no automated settlement). */
export interface SellerPayout {
  id: string;
  order_public_id: string;
  seller_organization_name: string;
  amount: string;
  status: SellerPayoutStatus;
  paid_at: string | null;
  note: string;
  created_at: string;
}

export interface PlatformSettings {
  gst_percent: string;
  commission_percent: string;
}

// ---- Phase 10: Dispatch and delivery ----
// No courier/ERP integration (out of scope); carrier_name/tracking_reference
// are free text entered by whoever dispatches. No delivery address is
// modelled (D-05's legal delivery-exception list is still a separate open
// item) - only status/carrier/tracking are tracked, never an address.

export type ShipmentStatus = 'dispatched' | 'in_transit' | 'delivered' | 'delivery_failed';

export interface DeliveryRecord {
  id: string;
  status: ShipmentStatus;
  note: string;
  created_at: string;
}

/** Same shape for every audience - no contact/address details exist on this
 * model at all. */
export interface Shipment {
  id: string;
  order: string;
  status: ShipmentStatus;
  carrier_name: string;
  tracking_reference: string;
  dispatched_at: string;
  delivered_at: string | null;
  failure_reason: string;
  delivery_records: DeliveryRecord[];
  created_at: string;
}

/** Super Admin monitoring view: adds both parties' organisation name. */
export interface AdminShipment extends Shipment {
  order_public_id: string;
  customer_organization_name: string;
  seller_organization_name: string;
}

export type NotificationType =
  | 'requirement_assigned'
  | 'quotation_shared'
  | 'order_confirmed'
  | 'order_payment_failed'
  | 'order_dispatched'
  | 'order_delivered'
  | 'order_completed';

/** In-app notification - one shape for every audience; a notification only
 * ever carries its own recipient's data. */
export interface Notification {
  id: string;
  notif_type: NotificationType;
  title: string;
  body: string;
  link: string;
  is_read: boolean;
  read_at: string | null;
  created_at: string;
}

// ---- Phase 11 (communications half): admin-mediated messaging threads ----

export type MessageSenderRole = 'customer' | 'seller' | 'admin';
export type MessageAudience = 'customer' | 'seller' | 'both' | 'internal';

/** What the customer or seller sees of their own thread - never the other
 * party's identity (which never appears in this queryset at all, D-05) and
 * never `audience` routing detail. A message reaches the other party only
 * if Super Admin relays it. */
export interface Message {
  id: string;
  sender_role: MessageSenderRole;
  body: string;
  created_at: string;
}

/** Super Admin's view: every message on the thread, plus its routing state. */
export interface AdminMessage extends Message {
  audience: MessageAudience;
}

export interface AdminThread {
  id: string;
  assignment: string;
  requirement_public_id: string;
  seller_organization_name: string;
  message_count: number;
  created_at: string;
}

// ---- Phase 12: reviews and complaints (D-14) ----

/** The customer's own review on their own order. */
export interface Review {
  id: string;
  order: string;
  rating: number;
  comment: string;
  created_at: string;
}

/** What the seller sees of a review on their own order - never the
 * customer's identity (D-05), only the order's public ID. */
export interface SellerReview {
  id: string;
  order_public_id: string;
  rating: number;
  comment: string;
  created_at: string;
}

export interface AdminReview extends SellerReview {
  customer_organization_name: string;
  seller_organization_name: string;
  is_hidden: boolean;
  hidden_reason: string;
}

export type ComplaintStatus = 'open' | 'in_review' | 'resolved' | 'rejected';
export type ComplaintRaisedBy = 'customer' | 'seller';

/** What the customer or seller sees of a complaint on their own order. */
export interface Complaint {
  id: string;
  public_id: string;
  order: string;
  order_public_id: string;
  raised_by_role: ComplaintRaisedBy;
  description: string;
  status: ComplaintStatus;
  resolution_note: string;
  resolved_at: string | null;
  created_at: string;
}

export interface AdminComplaint extends Complaint {
  customer_organization_name: string;
  seller_organization_name: string;
}

// ---- Phase 13: Advanced admin and analytics (FR-ADM-01) ----
// Revenue is a dev-stage approximation (paid, non-cancelled orders only) -
// not a reconciled accounting figure, same honesty standard as D-02's GST
// placeholder.

export interface MonthlyRevenuePoint {
  month: string;
  revenue: string;
}

export interface OrderKpis {
  total_orders: number;
  total_revenue: string;
  orders_by_status: Record<OrderStatus, number>;
  monthly_revenue: MonthlyRevenuePoint[];
}

export interface AdminKpis extends OrderKpis {
  active_sellers_count: number;
  pending_rfqs_count: number;
}

/** FR-ADM-02: read-only view of the existing append-only audit log. */
export interface AuditLogEntry {
  id: string;
  created_at: string;
  actor_public_id: string;
  action: string;
  target_type: string;
  target_id: string;
  metadata: Record<string, unknown>;
  ip_address: string | null;
}

/** FR-ADM-03: a generic platform setting (GST/commission keep their own
 * typed shape - PlatformSettings above). */
export interface PlatformSetting {
  key: string;
  value: unknown;
  description: string;
  is_public: boolean;
  created_at: string;
  updated_at: string;
}

// ---------------------------------------------------------------------------
// Public storefront (no login; D-13 revised 2026-12-05). Seller public IDs only.
// ---------------------------------------------------------------------------

export interface PublicCategory {
  id: string;
  name: string;
  slug: string;
  description: string;
  grade_count: number;
  seller_count: number;
  min_price: string | null;
}

export interface PublicSpecification {
  attribute_id: string;
  name: string;
  unit: string;
  value_text: string;
  value_number: string | null;
}

export interface PublicGrade {
  id: string;
  name: string;
  code: string;
  description: string;
  category: string;
  category_name: string;
  category_slug: string;
  specifications: PublicSpecification[];
  seller_count: number;
  min_price: string | null;
  max_price: string | null;
  min_moq_kg: string | null;
  in_stock: boolean;
  avg_rating: string | null;
  review_count: number;
  completed_orders: number;
  has_tds: boolean;
  has_sds: boolean;
  created_at: string;
}

export type StockStatus = 'in_stock' | 'limited' | 'out_of_stock';

export interface PublicOffer {
  /** Offer (listing) ID - send it as `listing` to request a quote from this seller. */
  id: string;
  seller_public_id: string;
  seller_since: number;
  seller_city: string;
  seller_state: string;
  seller_rating: string | null;
  seller_review_count: number;
  seller_completed_orders: number;
  kyc_verified: boolean;
  price_per_kg: string;
  display_unit: string;
  moq_kg: string;
  packaging: string;
  lead_time_days: number;
  stock_status: StockStatus;
}

export interface PublicReview {
  id: string;
  rating: number;
  comment: string;
  order_public_id: string;
  customer_public_id: string;
  seller_public_id: string;
  created_at: string;
}

export interface PublicSeller {
  seller_public_id: string;
  since: number;
  city: string;
  state: string;
  rating: string | null;
  review_count: number;
  completed_orders: number;
  categories: string[];
}

export interface CategoryFacets {
  numeric_attributes: {
    attribute_id: string;
    name: string;
    unit: string;
    min: string;
    max: string;
    grades: number;
  }[];
  text_attributes: {
    attribute_id: string;
    name: string;
    values: { value: string; grades: number }[];
  }[];
  states: { state: string; sellers: number }[];
  price_min: string | null;
  price_max: string | null;
}

export interface GradeRatingSummary {
  avg_rating: string | null;
  review_count: number;
  distribution: Record<string, number>;
}

export type GradeOrdering =
  'relevance' | 'price_asc' | 'price_desc' | 'rating' | 'sellers' | 'newest';
export type OfferOrdering = 'rating' | 'price' | 'moq' | 'lead_time';

export interface GradeSearchParams {
  category?: string;
  q?: string;
  min_price?: string;
  max_price?: string;
  in_stock?: boolean;
  listed?: boolean;
  min_rating?: string;
  has_tds?: boolean;
  state?: string;
  num_attr?: string;
  num_min?: string;
  num_max?: string;
  text_attr?: string;
  text_value?: string;
  ordering?: GradeOrdering;
  page?: number;
  page_size?: number;
}
