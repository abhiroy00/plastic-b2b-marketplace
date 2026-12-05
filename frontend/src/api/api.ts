import { createApi } from '@reduxjs/toolkit/query/react';
import type {
  AdminAssignment,
  AdminComplaint,
  AdminKpis,
  AdminListing,
  AdminMessage,
  AdminOrder,
  AdminPayment,
  AdminQuotation,
  AdminRequirement,
  AdminReview,
  AdminSellerProfile,
  AdminShipment,
  AdminThread,
  AdminUser,
  AuditLogEntry,
  ChangePasswordRequest,
  Complaint,
  ConfirmOtpRequest,
  CreateListingRequest,
  CustomerOrder,
  CustomerQuotation,
  Detail,
  EligibleSeller,
  InventoryTransaction,
  KycDocumentType,
  ListingBrowseItem,
  ListingFilters,
  LoginRequest,
  MaterialAttribute,
  MaterialCategory,
  MaterialGrade,
  Message,
  Notification,
  OrderKpis,
  Organization,
  OrganizationProfile,
  Paginated,
  Payment,
  CategoryFacets,
  GradeRatingSummary,
  GradeSearchParams,
  OfferOrdering,
  PublicCategory,
  PublicGrade,
  PublicOffer,
  PublicReview,
  PublicSeller,
  PasswordResetConfirmInput,
  PasswordResetRequestInput,
  PlatformSetting,
  PlatformSettings,
  RegisterRequest,
  Requirement,
  Review,
  SellerAssignment,
  SellerListing,
  SellerOrder,
  SellerPayout,
  SellerProfile,
  SellerQuotation,
  SellerReview,
  Shipment,
  SubmitQuotationRequest,
  SubmitRequirementRequest,
  UpdateListingRequest,
  UpdateMeRequest,
  User,
} from '@/types/api';
import { baseQueryWithReauth } from './baseQuery';

export const api = createApi({
  reducerPath: 'api',
  baseQuery: baseQueryWithReauth,
  tagTypes: [
    'Me',
    'Organizations',
    'OrganizationProfile',
    'AdminUsers',
    'SellerProfile',
    'AdminSellers',
    'MaterialCategories',
    'MaterialAttributes',
    'MaterialGrades',
    'ListingBrowse',
    'MyListings',
    'MyListingInventory',
    'AdminListings',
    'MyRequirements',
    'AdminRequirements',
    'MyAssignments',
    'AdminAssignments',
    'MyQuotations',
    'AdminQuotations',
    'CustomerQuotations',
    'MyOrders',
    'SellerOrders',
    'AdminOrders',
    'MyPayment',
    'AdminPayments',
    'AdminPayouts',
    'PlatformSettings',
    'MyShipments',
    'SellerShipments',
    'AdminShipments',
    'MyNotifications',
    'MyMessages',
    'SellerMessages',
    'AdminMessages',
    'MyReview',
    'SellerReviews',
    'AdminReviews',
    'MyComplaints',
    'SellerComplaints',
    'AdminComplaints',
    'AdminKpis',
    'SellerKpis',
    'AuditLog',
    'AdminSettings',
    'Storefront',
  ],
  endpoints: (build) => ({
    getMe: build.query<User, void>({
      query: () => '/auth/me/',
      providesTags: ['Me'],
    }),
    updateMe: build.mutation<User, UpdateMeRequest>({
      query: (body) => ({ url: '/auth/me/', method: 'PATCH', body }),
      invalidatesTags: ['Me'],
    }),
    login: build.mutation<User, LoginRequest>({
      query: (body) => ({ url: '/auth/login/', method: 'POST', body }),
      invalidatesTags: ['Me'],
    }),
    logout: build.mutation<void, void>({
      query: () => ({ url: '/auth/logout/', method: 'POST' }),
    }),
    register: build.mutation<User, RegisterRequest>({
      query: (body) => ({ url: '/auth/register/', method: 'POST', body }),
      invalidatesTags: ['Me'],
    }),
    requestEmailVerification: build.mutation<Detail, void>({
      query: () => ({ url: '/auth/email/verify/request/', method: 'POST' }),
    }),
    confirmEmailVerification: build.mutation<User, ConfirmOtpRequest>({
      query: (body) => ({ url: '/auth/email/verify/confirm/', method: 'POST', body }),
      invalidatesTags: ['Me'],
    }),
    requestPasswordReset: build.mutation<Detail, PasswordResetRequestInput>({
      query: (body) => ({ url: '/auth/password/reset/request/', method: 'POST', body }),
    }),
    confirmPasswordReset: build.mutation<Detail, PasswordResetConfirmInput>({
      query: (body) => ({ url: '/auth/password/reset/confirm/', method: 'POST', body }),
    }),
    changePassword: build.mutation<Detail, ChangePasswordRequest>({
      query: (body) => ({ url: '/auth/password/change/', method: 'POST', body }),
    }),
    getOrganizations: build.query<Paginated<Organization>, { page?: number } | void>({
      query: (params) => ({ url: '/organizations/', params: params ?? {} }),
      providesTags: ['Organizations'],
    }),
    getOrganizationProfile: build.query<OrganizationProfile, string>({
      query: (orgId) => `/organizations/${orgId}/profile/`,
      providesTags: ['OrganizationProfile'],
    }),
    updateOrganizationProfile: build.mutation<
      OrganizationProfile,
      { orgId: string; data: Partial<OrganizationProfile> }
    >({
      query: ({ orgId, data }) => ({
        url: `/organizations/${orgId}/profile/`,
        method: 'PUT',
        body: data,
      }),
      invalidatesTags: ['OrganizationProfile'],
    }),
    getAdminUsers: build.query<Paginated<AdminUser>, { role?: string; page?: number } | void>({
      query: (params) => ({ url: '/auth/admin/users/', params: params ?? {} }),
      providesTags: ['AdminUsers'],
    }),
    getSellerProfile: build.query<SellerProfile, void>({
      query: () => '/sellers/me/',
      providesTags: ['SellerProfile'],
    }),
    uploadKycDocument: build.mutation<
      SellerProfile,
      { document_type: KycDocumentType; file: File }
    >({
      query: ({ document_type, file }) => {
        const body = new FormData();
        body.append('document_type', document_type);
        body.append('file', file);
        return { url: '/sellers/me/documents/', method: 'POST', body };
      },
      invalidatesTags: ['SellerProfile'],
    }),
    getAdminSellers: build.query<
      Paginated<AdminSellerProfile>,
      { status?: string; page?: number } | void
    >({
      query: (params) => ({ url: '/sellers/admin/', params: params ?? {} }),
      providesTags: ['AdminSellers'],
    }),
    getAdminSellerDetail: build.query<AdminSellerProfile, string>({
      query: (organizationId) => `/sellers/admin/${organizationId}/`,
      providesTags: ['AdminSellers'],
    }),
    approveSeller: build.mutation<AdminSellerProfile, string>({
      query: (organizationId) => ({
        url: `/sellers/admin/${organizationId}/approve/`,
        method: 'POST',
      }),
      invalidatesTags: ['AdminSellers'],
    }),
    rejectSeller: build.mutation<AdminSellerProfile, { organizationId: string; reason: string }>({
      query: ({ organizationId, reason }) => ({
        url: `/sellers/admin/${organizationId}/reject/`,
        method: 'POST',
        body: { reason },
      }),
      invalidatesTags: ['AdminSellers'],
    }),
    requestSellerResubmission: build.mutation<
      AdminSellerProfile,
      { organizationId: string; reason: string }
    >({
      query: ({ organizationId, reason }) => ({
        url: `/sellers/admin/${organizationId}/request-resubmission/`,
        method: 'POST',
        body: { reason },
      }),
      invalidatesTags: ['AdminSellers'],
    }),
    suspendSeller: build.mutation<AdminSellerProfile, { organizationId: string; reason: string }>({
      query: ({ organizationId, reason }) => ({
        url: `/sellers/admin/${organizationId}/suspend/`,
        method: 'POST',
        body: { reason },
      }),
      invalidatesTags: ['AdminSellers'],
    }),
    reinstateSeller: build.mutation<AdminSellerProfile, string>({
      query: (organizationId) => ({
        url: `/sellers/admin/${organizationId}/reinstate/`,
        method: 'POST',
      }),
      invalidatesTags: ['AdminSellers'],
    }),

    // Phase 4: catalog
    getMaterialCategories: build.query<Paginated<MaterialCategory>, void>({
      query: () => '/catalog/categories/',
      providesTags: ['MaterialCategories'],
    }),
    createMaterialCategory: build.mutation<
      MaterialCategory,
      { name: string; description?: string }
    >({
      query: (body) => ({ url: '/catalog/categories/', method: 'POST', body }),
      invalidatesTags: ['MaterialCategories'],
    }),
    getMaterialAttributes: build.query<Paginated<MaterialAttribute>, void>({
      query: () => '/catalog/attributes/',
      providesTags: ['MaterialAttributes'],
    }),
    createMaterialAttribute: build.mutation<
      MaterialAttribute,
      { name: string; category?: string | null; unit?: string; data_type: string }
    >({
      query: (body) => ({ url: '/catalog/attributes/', method: 'POST', body }),
      invalidatesTags: ['MaterialAttributes'],
    }),
    getMaterialGrades: build.query<Paginated<MaterialGrade>, { category?: string } | void>({
      query: (params) => ({ url: '/catalog/grades/', params: params ?? {} }),
      providesTags: ['MaterialGrades'],
    }),
    createMaterialGrade: build.mutation<
      MaterialGrade,
      { category: string; name: string; code?: string; description?: string }
    >({
      query: (body) => ({ url: '/catalog/grades/', method: 'POST', body }),
      invalidatesTags: ['MaterialGrades'],
    }),
    setGradeSpecification: build.mutation<
      MaterialGrade,
      { gradeId: string; attribute: string; value: string }
    >({
      query: ({ gradeId, attribute, value }) => ({
        url: `/catalog/grades/${gradeId}/specifications/`,
        method: 'POST',
        body: { attribute, value },
      }),
      invalidatesTags: ['MaterialGrades'],
    }),
    uploadGradeDocuments: build.mutation<
      MaterialGrade,
      { gradeId: string; tds_file?: File; sds_file?: File }
    >({
      query: ({ gradeId, tds_file, sds_file }) => {
        const body = new FormData();
        if (tds_file) body.append('tds_file', tds_file);
        if (sds_file) body.append('sds_file', sds_file);
        return { url: `/catalog/grades/${gradeId}/documents/`, method: 'POST', body };
      },
      invalidatesTags: ['MaterialGrades'],
    }),

    // Phase 4: listings browse (customer/any authenticated role)
    getListings: build.query<Paginated<ListingBrowseItem>, ListingFilters | void>({
      query: (params) => ({ url: '/listings/', params: params ?? {} }),
      providesTags: ['ListingBrowse'],
    }),

    // Phase 4: seller's own listings
    getMyListings: build.query<Paginated<SellerListing>, void>({
      query: () => '/listings/mine/',
      providesTags: ['MyListings'],
    }),
    createMyListing: build.mutation<SellerListing, CreateListingRequest>({
      query: (body) => ({ url: '/listings/mine/', method: 'POST', body }),
      invalidatesTags: ['MyListings'],
    }),
    updateMyListing: build.mutation<SellerListing, { id: string; data: UpdateListingRequest }>({
      query: ({ id, data }) => ({ url: `/listings/mine/${id}/`, method: 'PATCH', body: data }),
      invalidatesTags: ['MyListings'],
    }),
    activateMyListing: build.mutation<SellerListing, string>({
      query: (id) => ({ url: `/listings/mine/${id}/activate/`, method: 'POST' }),
      invalidatesTags: ['MyListings'],
    }),
    deactivateMyListing: build.mutation<SellerListing, string>({
      query: (id) => ({ url: `/listings/mine/${id}/deactivate/`, method: 'POST' }),
      invalidatesTags: ['MyListings'],
    }),
    getMyListingInventory: build.query<Paginated<InventoryTransaction>, string>({
      query: (id) => `/listings/mine/${id}/inventory/`,
      providesTags: ['MyListingInventory'],
    }),
    adjustMyListingInventory: build.mutation<
      InventoryTransaction,
      { id: string; change_kg: string; transaction_type: 'restock' | 'adjustment'; note?: string }
    >({
      query: ({ id, ...body }) => ({
        url: `/listings/mine/${id}/inventory/`,
        method: 'POST',
        body,
      }),
      invalidatesTags: ['MyListingInventory', 'MyListings'],
    }),

    // Phase 4: admin listing approval
    getAdminListings: build.query<Paginated<AdminListing>, { status?: string } | void>({
      query: (params) => ({ url: '/listings/admin/', params: params ?? {} }),
      providesTags: ['AdminListings'],
    }),
    approveListing: build.mutation<AdminListing, string>({
      query: (id) => ({ url: `/listings/admin/${id}/approve/`, method: 'POST' }),
      invalidatesTags: ['AdminListings', 'ListingBrowse'],
    }),
    rejectListing: build.mutation<AdminListing, { id: string; reason: string }>({
      query: ({ id, reason }) => ({
        url: `/listings/admin/${id}/reject/`,
        method: 'POST',
        body: { reason },
      }),
      invalidatesTags: ['AdminListings', 'ListingBrowse'],
    }),

    // Phase 5: customer requirements (RFQ)
    getMyRequirements: build.query<Requirement[], void>({
      query: () => '/requirements/mine/',
      providesTags: ['MyRequirements'],
    }),
    submitRequirement: build.mutation<Requirement, SubmitRequirementRequest>({
      query: (body) => ({ url: '/requirements/mine/', method: 'POST', body }),
      invalidatesTags: ['MyRequirements'],
    }),
    cancelMyRequirement: build.mutation<Requirement, { id: string; reason: string }>({
      query: ({ id, reason }) => ({
        url: `/requirements/mine/${id}/cancel/`,
        method: 'POST',
        body: { reason },
      }),
      invalidatesTags: ['MyRequirements'],
    }),

    // Phase 5: admin RFQ review
    getAdminRequirements: build.query<
      Paginated<AdminRequirement>,
      { status?: string; is_escalated?: boolean } | void
    >({
      query: (params) => ({ url: '/requirements/admin/', params: params ?? {} }),
      providesTags: ['AdminRequirements'],
    }),
    cancelAdminRequirement: build.mutation<AdminRequirement, { id: string; reason: string }>({
      query: ({ id, reason }) => ({
        url: `/requirements/admin/${id}/cancel/`,
        method: 'POST',
        body: { reason },
      }),
      invalidatesTags: ['AdminRequirements'],
    }),
    escalateRequirement: build.mutation<AdminRequirement, { id: string; note: string }>({
      query: ({ id, note }) => ({
        url: `/requirements/admin/${id}/escalate/`,
        method: 'POST',
        body: { note },
      }),
      invalidatesTags: ['AdminRequirements'],
    }),

    // Phase 5: admin seller assignment
    getEligibleSellers: build.query<EligibleSeller[], string>({
      query: (requirementId) =>
        `/assignments/admin/requirements/${requirementId}/eligible-sellers/`,
    }),
    assignSellers: build.mutation<
      AdminAssignment[],
      { requirementId: string; sellerProfileIds: string[] }
    >({
      query: ({ requirementId, sellerProfileIds }) => ({
        url: `/assignments/admin/requirements/${requirementId}/assign/`,
        method: 'POST',
        body: { seller_profile_ids: sellerProfileIds },
      }),
      invalidatesTags: ['AdminRequirements', 'AdminAssignments'],
    }),
    getAdminAssignments: build.query<Paginated<AdminAssignment>, { requirement?: string } | void>({
      query: (params) => ({ url: '/assignments/admin/', params: params ?? {} }),
      providesTags: ['AdminAssignments'],
    }),

    // Phase 5: seller's own assignments
    getMyAssignments: build.query<Paginated<SellerAssignment>, void>({
      query: () => '/assignments/mine/',
      providesTags: ['MyAssignments'],
    }),
    acceptAssignment: build.mutation<SellerAssignment, string>({
      query: (id) => ({ url: `/assignments/mine/${id}/accept/`, method: 'POST' }),
      invalidatesTags: ['MyAssignments'],
    }),
    rejectAssignment: build.mutation<SellerAssignment, { id: string; reason: string }>({
      query: ({ id, reason }) => ({
        url: `/assignments/mine/${id}/reject/`,
        method: 'POST',
        body: { reason },
      }),
      invalidatesTags: ['MyAssignments'],
    }),

    // Phase 7: seller's own quotations
    getMyQuotations: build.query<Paginated<SellerQuotation>, void>({
      query: () => '/quotations/mine/',
      providesTags: ['MyQuotations'],
    }),
    submitQuotation: build.mutation<
      SellerQuotation,
      { assignmentId: string; data: SubmitQuotationRequest }
    >({
      query: ({ assignmentId, data }) => ({
        url: `/quotations/mine/assignments/${assignmentId}/submit/`,
        method: 'POST',
        body: data,
      }),
      invalidatesTags: ['MyQuotations', 'AdminQuotations'],
    }),

    // Phase 7: admin quotation review
    getAdminQuotations: build.query<
      Paginated<AdminQuotation>,
      { status?: string; requirement?: string } | void
    >({
      query: (params) => ({ url: '/quotations/admin/', params: params ?? {} }),
      providesTags: ['AdminQuotations'],
    }),
    requestQuotationRevision: build.mutation<AdminQuotation, { id: string; note: string }>({
      query: ({ id, note }) => ({
        url: `/quotations/admin/${id}/request-revision/`,
        method: 'POST',
        body: { note },
      }),
      invalidatesTags: ['AdminQuotations', 'MyQuotations'],
    }),
    shareQuotation: build.mutation<AdminQuotation, string>({
      query: (id) => ({ url: `/quotations/admin/${id}/share/`, method: 'POST' }),
      invalidatesTags: ['AdminQuotations', 'CustomerQuotations'],
    }),

    // Phase 7: customer compare/approve
    getCustomerQuotations: build.query<
      Paginated<CustomerQuotation>,
      { requirement?: string } | void
    >({
      query: (params) => ({ url: '/quotations/customer/', params: params ?? {} }),
      providesTags: ['CustomerQuotations'],
    }),
    approveQuotation: build.mutation<CustomerQuotation, string>({
      query: (id) => ({ url: `/quotations/customer/${id}/approve/`, method: 'POST' }),
      invalidatesTags: ['CustomerQuotations'],
    }),
    rejectQuotation: build.mutation<CustomerQuotation, { id: string; reason: string }>({
      query: ({ id, reason }) => ({
        url: `/quotations/customer/${id}/reject/`,
        method: 'POST',
        body: { reason },
      }),
      invalidatesTags: ['CustomerQuotations'],
    }),

    // Phase 8: customer's own orders
    getMyOrders: build.query<Paginated<CustomerOrder>, void>({
      query: () => '/orders/mine/',
      providesTags: ['MyOrders'],
    }),
    cancelMyOrder: build.mutation<CustomerOrder, { id: string; reason: string }>({
      query: ({ id, reason }) => ({
        url: `/orders/mine/${id}/cancel/`,
        method: 'POST',
        body: { reason },
      }),
      invalidatesTags: ['MyOrders'],
    }),

    // Phase 8: seller's own orders (read-only this phase)
    getSellerOrders: build.query<Paginated<SellerOrder>, void>({
      query: () => '/orders/seller/',
      providesTags: ['SellerOrders'],
    }),

    // Phase 8: admin order management
    getAdminOrders: build.query<Paginated<AdminOrder>, { status?: string } | void>({
      query: (params) => ({ url: '/orders/admin/', params: params ?? {} }),
      providesTags: ['AdminOrders'],
    }),
    cancelAdminOrder: build.mutation<AdminOrder, { id: string; reason: string }>({
      query: ({ id, reason }) => ({
        url: `/orders/admin/${id}/cancel/`,
        method: 'POST',
        body: { reason },
      }),
      invalidatesTags: ['AdminOrders'],
    }),
    confirmOrderPayment: build.mutation<AdminOrder, string>({
      query: (id) => ({ url: `/orders/admin/${id}/confirm-payment/`, method: 'POST' }),
      invalidatesTags: ['AdminOrders'],
    }),
    failOrderPayment: build.mutation<AdminOrder, { id: string; reason: string }>({
      query: ({ id, reason }) => ({
        url: `/orders/admin/${id}/fail-payment/`,
        method: 'POST',
        body: { reason },
      }),
      invalidatesTags: ['AdminOrders'],
    }),
    retryOrderPayment: build.mutation<AdminOrder, string>({
      query: (id) => ({ url: `/orders/admin/${id}/retry-payment/`, method: 'POST' }),
      invalidatesTags: ['AdminOrders'],
    }),

    // Phase 9: customer's own payment on an order (D-03: platform collects via
    // Razorpay; dev stub when no real credentials are configured)
    createPaymentOrder: build.mutation<Payment, string>({
      query: (orderId) => ({ url: `/payments/mine/orders/${orderId}/create/`, method: 'POST' }),
      invalidatesTags: ['MyOrders', 'MyPayment'],
    }),
    confirmPayment: build.mutation<
      Payment,
      { orderId: string; razorpay_payment_id: string; razorpay_signature?: string }
    >({
      query: ({ orderId, ...body }) => ({
        url: `/payments/mine/orders/${orderId}/confirm/`,
        method: 'POST',
        body,
      }),
      invalidatesTags: ['MyOrders', 'MyPayment'],
    }),

    // Phase 9: admin payments, payouts and platform GST/commission settings
    getAdminPayments: build.query<Paginated<AdminPayment>, { status?: string } | void>({
      query: (params) => ({ url: '/payments/admin/', params: params ?? {} }),
      providesTags: ['AdminPayments'],
    }),
    getAdminPayouts: build.query<Paginated<SellerPayout>, { status?: string } | void>({
      query: (params) => ({ url: '/payments/admin/payouts/', params: params ?? {} }),
      providesTags: ['AdminPayouts'],
    }),
    markPayoutPaid: build.mutation<SellerPayout, { id: string; note?: string }>({
      query: ({ id, note }) => ({
        url: `/payments/admin/payouts/${id}/mark-paid/`,
        method: 'POST',
        body: { note: note ?? '' },
      }),
      invalidatesTags: ['AdminPayouts'],
    }),
    getPlatformSettings: build.query<PlatformSettings, void>({
      query: () => '/payments/admin/settings/',
      providesTags: ['PlatformSettings'],
    }),
    updatePlatformSettings: build.mutation<PlatformSettings, PlatformSettings>({
      query: (body) => ({ url: '/payments/admin/settings/', method: 'PUT', body }),
      invalidatesTags: ['PlatformSettings'],
    }),

    // Phase 10: dispatch and delivery
    getMyShipments: build.query<Shipment[], string>({
      query: (orderId) => `/logistics/mine/orders/${orderId}/shipments/`,
      providesTags: ['MyShipments'],
    }),
    confirmReceipt: build.mutation<CustomerOrder, string>({
      query: (orderId) => ({
        url: `/logistics/mine/orders/${orderId}/confirm-receipt/`,
        method: 'POST',
      }),
      invalidatesTags: ['MyOrders', 'MyShipments'],
    }),
    getSellerShipments: build.query<Shipment[], string>({
      query: (orderId) => `/logistics/seller/orders/${orderId}/shipments/`,
      providesTags: ['SellerShipments'],
    }),
    dispatchOrder: build.mutation<
      Shipment,
      { orderId: string; carrier_name?: string; tracking_reference?: string }
    >({
      query: ({ orderId, ...body }) => ({
        url: `/logistics/seller/orders/${orderId}/dispatch/`,
        method: 'POST',
        body,
      }),
      invalidatesTags: ['SellerOrders', 'SellerShipments'],
    }),
    markShipmentInTransit: build.mutation<Shipment, { orderId: string; note?: string }>({
      query: ({ orderId, note }) => ({
        url: `/logistics/seller/orders/${orderId}/mark-in-transit/`,
        method: 'POST',
        body: { note: note ?? '' },
      }),
      invalidatesTags: ['SellerOrders', 'SellerShipments'],
    }),
    markShipmentDelivered: build.mutation<Shipment, { orderId: string; note?: string }>({
      query: ({ orderId, note }) => ({
        url: `/logistics/seller/orders/${orderId}/mark-delivered/`,
        method: 'POST',
        body: { note: note ?? '' },
      }),
      invalidatesTags: ['SellerOrders', 'SellerShipments'],
    }),
    markShipmentDeliveryFailed: build.mutation<Shipment, { orderId: string; reason: string }>({
      query: ({ orderId, reason }) => ({
        url: `/logistics/seller/orders/${orderId}/mark-delivery-failed/`,
        method: 'POST',
        body: { reason },
      }),
      invalidatesTags: ['SellerOrders', 'SellerShipments'],
    }),
    redispatchOrder: build.mutation<
      Shipment,
      { orderId: string; carrier_name?: string; tracking_reference?: string }
    >({
      query: ({ orderId, ...body }) => ({
        url: `/logistics/seller/orders/${orderId}/redispatch/`,
        method: 'POST',
        body,
      }),
      invalidatesTags: ['SellerOrders', 'SellerShipments'],
    }),
    getAdminShipments: build.query<Paginated<AdminShipment>, { status?: string } | void>({
      query: (params) => ({ url: '/logistics/admin/', params: params ?? {} }),
      providesTags: ['AdminShipments'],
    }),
    getAdminOrderShipments: build.query<AdminShipment[], string>({
      query: (orderId) => `/logistics/admin/orders/${orderId}/shipments/`,
      providesTags: ['AdminShipments'],
    }),
    adminCompleteOrder: build.mutation<AdminOrder, string>({
      query: (orderId) => ({
        url: `/logistics/admin/orders/${orderId}/complete/`,
        method: 'POST',
      }),
      invalidatesTags: ['AdminOrders', 'AdminShipments'],
    }),

    // Phase 11: in-app notifications (dev-only email alongside, D-16)
    getMyNotifications: build.query<Paginated<Notification>, { is_read?: boolean } | void>({
      query: (params) => ({ url: '/notifications/mine/', params: params ?? {} }),
      providesTags: ['MyNotifications'],
    }),
    getMyUnreadNotificationCount: build.query<{ unread_count: number }, void>({
      query: () => '/notifications/mine/unread-count/',
      providesTags: ['MyNotifications'],
    }),
    markNotificationRead: build.mutation<Notification, string>({
      query: (id) => ({ url: `/notifications/mine/${id}/read/`, method: 'POST' }),
      invalidatesTags: ['MyNotifications'],
    }),
    markAllNotificationsRead: build.mutation<{ marked: number }, void>({
      query: () => ({ url: '/notifications/mine/read-all/', method: 'POST' }),
      invalidatesTags: ['MyNotifications'],
    }),

    // Phase 11 (communications half): admin-mediated messaging threads
    getMyMessages: build.query<Message[], string>({
      query: (assignmentId) => `/communications/mine/assignments/${assignmentId}/messages/`,
      providesTags: ['MyMessages'],
    }),
    postMyMessage: build.mutation<Message, { assignmentId: string; body: string }>({
      query: ({ assignmentId, body }) => ({
        url: `/communications/mine/assignments/${assignmentId}/messages/`,
        method: 'POST',
        body: { body },
      }),
      invalidatesTags: ['MyMessages'],
    }),
    getSellerMessages: build.query<Message[], string>({
      query: (assignmentId) => `/communications/seller/assignments/${assignmentId}/messages/`,
      providesTags: ['SellerMessages'],
    }),
    postSellerMessage: build.mutation<Message, { assignmentId: string; body: string }>({
      query: ({ assignmentId, body }) => ({
        url: `/communications/seller/assignments/${assignmentId}/messages/`,
        method: 'POST',
        body: { body },
      }),
      invalidatesTags: ['SellerMessages'],
    }),
    getAdminThreads: build.query<Paginated<AdminThread>, void>({
      query: () => '/communications/admin/',
      providesTags: ['AdminMessages'],
    }),
    getAdminMessages: build.query<AdminMessage[], string>({
      query: (assignmentId) => `/communications/admin/assignments/${assignmentId}/messages/`,
      providesTags: ['AdminMessages'],
    }),
    postAdminMessage: build.mutation<
      AdminMessage,
      { assignmentId: string; body: string; audience: 'customer' | 'seller' | 'both' | 'internal' }
    >({
      query: ({ assignmentId, ...body }) => ({
        url: `/communications/admin/assignments/${assignmentId}/messages/`,
        method: 'POST',
        body,
      }),
      invalidatesTags: ['AdminMessages'],
    }),

    // Phase 12: reviews (D-14 - verified only, auto-published)
    getMyReview: build.query<Review | null, string>({
      query: (orderId) => `/reviews/mine/orders/${orderId}/`,
      providesTags: ['MyReview'],
    }),
    createReview: build.mutation<Review, { orderId: string; rating: number; comment?: string }>({
      query: ({ orderId, ...body }) => ({
        url: `/reviews/mine/orders/${orderId}/`,
        method: 'POST',
        body,
      }),
      invalidatesTags: ['MyReview'],
    }),
    getSellerReviews: build.query<Paginated<SellerReview>, void>({
      query: () => '/reviews/seller/',
      providesTags: ['SellerReviews'],
    }),
    getAdminReviews: build.query<Paginated<AdminReview>, { is_hidden?: boolean } | void>({
      query: (params) => ({ url: '/reviews/admin/', params: params ?? {} }),
      providesTags: ['AdminReviews'],
    }),
    hideReview: build.mutation<AdminReview, { id: string; reason: string }>({
      query: ({ id, reason }) => ({
        url: `/reviews/admin/${id}/hide/`,
        method: 'POST',
        body: { reason },
      }),
      invalidatesTags: ['AdminReviews'],
    }),
    unhideReview: build.mutation<AdminReview, string>({
      query: (id) => ({ url: `/reviews/admin/${id}/unhide/`, method: 'POST' }),
      invalidatesTags: ['AdminReviews'],
    }),

    // Phase 12: complaints/disputes (D-14 - admin-mediated resolution only)
    getMyComplaints: build.query<Paginated<Complaint>, void>({
      query: () => '/complaints/mine/',
      providesTags: ['MyComplaints'],
    }),
    raiseMyComplaint: build.mutation<Complaint, { orderId: string; description: string }>({
      query: ({ orderId, description }) => ({
        url: `/complaints/mine/orders/${orderId}/raise/`,
        method: 'POST',
        body: { description },
      }),
      invalidatesTags: ['MyComplaints'],
    }),
    getSellerComplaints: build.query<Paginated<Complaint>, void>({
      query: () => '/complaints/seller/',
      providesTags: ['SellerComplaints'],
    }),
    raiseSellerComplaint: build.mutation<Complaint, { orderId: string; description: string }>({
      query: ({ orderId, description }) => ({
        url: `/complaints/seller/orders/${orderId}/raise/`,
        method: 'POST',
        body: { description },
      }),
      invalidatesTags: ['SellerComplaints'],
    }),
    getAdminComplaints: build.query<Paginated<AdminComplaint>, { status?: string } | void>({
      query: (params) => ({ url: '/complaints/admin/', params: params ?? {} }),
      providesTags: ['AdminComplaints'],
    }),
    markComplaintInReview: build.mutation<AdminComplaint, string>({
      query: (id) => ({ url: `/complaints/admin/${id}/mark-in-review/`, method: 'POST' }),
      invalidatesTags: ['AdminComplaints'],
    }),
    resolveComplaint: build.mutation<AdminComplaint, { id: string; resolution_note: string }>({
      query: ({ id, resolution_note }) => ({
        url: `/complaints/admin/${id}/resolve/`,
        method: 'POST',
        body: { resolution_note },
      }),
      invalidatesTags: ['AdminComplaints'],
    }),
    rejectComplaint: build.mutation<AdminComplaint, { id: string; resolution_note: string }>({
      query: ({ id, resolution_note }) => ({
        url: `/complaints/admin/${id}/reject/`,
        method: 'POST',
        body: { resolution_note },
      }),
      invalidatesTags: ['AdminComplaints'],
    }),

    // Phase 13: KPI dashboards, CSV reports, audit log, generic platform settings (FR-ADM-01..03)
    getAdminKpis: build.query<AdminKpis, void>({
      query: () => '/analytics/admin/kpis/',
      providesTags: ['AdminKpis'],
    }),
    getSellerKpis: build.query<OrderKpis, void>({
      query: () => '/analytics/seller/kpis/',
      providesTags: ['SellerKpis'],
    }),
    getAuditLog: build.query<
      Paginated<AuditLogEntry>,
      { action?: string; target_type?: string } | void
    >({
      query: (params) => ({ url: '/audit/admin/', params: params ?? {} }),
      providesTags: ['AuditLog'],
    }),
    getAdminSettings: build.query<PlatformSetting[], void>({
      query: () => '/admin/settings/',
      providesTags: ['AdminSettings'],
    }),
    upsertAdminSetting: build.mutation<
      PlatformSetting,
      { key: string; value: unknown; description?: string; is_public?: boolean }
    >({
      query: ({ key, ...body }) => ({ url: `/admin/settings/${key}/`, method: 'PUT', body }),
      invalidatesTags: ['AdminSettings'],
    }),

    // Public storefront - readable without login (D-13 revised).
    getStoreCategories: build.query<Paginated<PublicCategory>, void>({
      query: () => ({ url: '/storefront/categories/', params: { page_size: 50 } }),
      providesTags: ['Storefront'],
    }),
    getStoreCategory: build.query<PublicCategory, string>({
      query: (slug) => `/storefront/categories/${slug}/`,
      providesTags: ['Storefront'],
    }),
    getStoreCategoryFacets: build.query<CategoryFacets, string>({
      query: (slug) => `/storefront/categories/${slug}/facets/`,
      providesTags: ['Storefront'],
    }),
    getStoreGrades: build.query<Paginated<PublicGrade>, GradeSearchParams>({
      query: (params) => ({
        url: '/storefront/grades/',
        params: Object.fromEntries(
          Object.entries(params).filter(([, v]) => v !== undefined && v !== '' && v !== false),
        ),
      }),
      providesTags: ['Storefront'],
    }),
    getStoreGrade: build.query<PublicGrade, string>({
      query: (id) => `/storefront/grades/${id}/`,
      providesTags: ['Storefront'],
    }),
    getStoreGradeOffers: build.query<
      Paginated<PublicOffer>,
      { id: string; ordering?: OfferOrdering; page?: number }
    >({
      query: ({ id, ...params }) => ({ url: `/storefront/grades/${id}/offers/`, params }),
      providesTags: ['Storefront'],
    }),
    getStoreGradeReviews: build.query<Paginated<PublicReview>, { id: string; page?: number }>({
      query: ({ id, ...params }) => ({ url: `/storefront/grades/${id}/reviews/`, params }),
      providesTags: ['Storefront'],
    }),
    getStoreGradeRatingSummary: build.query<GradeRatingSummary, string>({
      query: (id) => `/storefront/grades/${id}/rating-summary/`,
      providesTags: ['Storefront'],
    }),
    getStoreTopSellers: build.query<PublicSeller[], void>({
      query: () => '/storefront/sellers/top/',
      providesTags: ['Storefront'],
    }),
  }),
});

export const {
  useGetMeQuery,
  useUpdateMeMutation,
  useLoginMutation,
  useLogoutMutation,
  useRegisterMutation,
  useRequestEmailVerificationMutation,
  useConfirmEmailVerificationMutation,
  useRequestPasswordResetMutation,
  useConfirmPasswordResetMutation,
  useChangePasswordMutation,
  useGetOrganizationsQuery,
  useGetOrganizationProfileQuery,
  useUpdateOrganizationProfileMutation,
  useGetAdminUsersQuery,
  useGetSellerProfileQuery,
  useUploadKycDocumentMutation,
  useGetAdminSellersQuery,
  useGetAdminSellerDetailQuery,
  useApproveSellerMutation,
  useRejectSellerMutation,
  useRequestSellerResubmissionMutation,
  useSuspendSellerMutation,
  useReinstateSellerMutation,
  useGetMaterialCategoriesQuery,
  useCreateMaterialCategoryMutation,
  useGetMaterialAttributesQuery,
  useCreateMaterialAttributeMutation,
  useGetMaterialGradesQuery,
  useCreateMaterialGradeMutation,
  useSetGradeSpecificationMutation,
  useUploadGradeDocumentsMutation,
  useGetListingsQuery,
  useGetMyListingsQuery,
  useCreateMyListingMutation,
  useUpdateMyListingMutation,
  useActivateMyListingMutation,
  useDeactivateMyListingMutation,
  useGetMyListingInventoryQuery,
  useAdjustMyListingInventoryMutation,
  useGetAdminListingsQuery,
  useApproveListingMutation,
  useRejectListingMutation,
  useGetMyRequirementsQuery,
  useSubmitRequirementMutation,
  useCancelMyRequirementMutation,
  useGetAdminRequirementsQuery,
  useCancelAdminRequirementMutation,
  useEscalateRequirementMutation,
  useGetEligibleSellersQuery,
  useAssignSellersMutation,
  useGetAdminAssignmentsQuery,
  useGetMyAssignmentsQuery,
  useAcceptAssignmentMutation,
  useRejectAssignmentMutation,
  useGetMyQuotationsQuery,
  useSubmitQuotationMutation,
  useGetAdminQuotationsQuery,
  useRequestQuotationRevisionMutation,
  useShareQuotationMutation,
  useGetCustomerQuotationsQuery,
  useApproveQuotationMutation,
  useRejectQuotationMutation,
  useGetMyOrdersQuery,
  useCancelMyOrderMutation,
  useGetSellerOrdersQuery,
  useGetAdminOrdersQuery,
  useCancelAdminOrderMutation,
  useConfirmOrderPaymentMutation,
  useFailOrderPaymentMutation,
  useRetryOrderPaymentMutation,
  useCreatePaymentOrderMutation,
  useConfirmPaymentMutation,
  useGetAdminPaymentsQuery,
  useGetAdminPayoutsQuery,
  useMarkPayoutPaidMutation,
  useGetPlatformSettingsQuery,
  useUpdatePlatformSettingsMutation,
  useGetMyShipmentsQuery,
  useConfirmReceiptMutation,
  useGetSellerShipmentsQuery,
  useDispatchOrderMutation,
  useMarkShipmentInTransitMutation,
  useMarkShipmentDeliveredMutation,
  useMarkShipmentDeliveryFailedMutation,
  useRedispatchOrderMutation,
  useGetAdminShipmentsQuery,
  useGetAdminOrderShipmentsQuery,
  useAdminCompleteOrderMutation,
  useGetMyNotificationsQuery,
  useGetMyUnreadNotificationCountQuery,
  useMarkNotificationReadMutation,
  useMarkAllNotificationsReadMutation,
  useGetMyMessagesQuery,
  usePostMyMessageMutation,
  useGetSellerMessagesQuery,
  usePostSellerMessageMutation,
  useGetAdminThreadsQuery,
  useGetAdminMessagesQuery,
  usePostAdminMessageMutation,
  useGetMyReviewQuery,
  useCreateReviewMutation,
  useGetSellerReviewsQuery,
  useGetAdminReviewsQuery,
  useHideReviewMutation,
  useUnhideReviewMutation,
  useGetMyComplaintsQuery,
  useRaiseMyComplaintMutation,
  useGetSellerComplaintsQuery,
  useRaiseSellerComplaintMutation,
  useGetAdminComplaintsQuery,
  useMarkComplaintInReviewMutation,
  useResolveComplaintMutation,
  useRejectComplaintMutation,
  useGetAdminKpisQuery,
  useGetSellerKpisQuery,
  useGetAuditLogQuery,
  useGetAdminSettingsQuery,
  useUpsertAdminSettingMutation,
  useGetStoreCategoriesQuery,
  useGetStoreCategoryQuery,
  useGetStoreCategoryFacetsQuery,
  useGetStoreGradesQuery,
  useGetStoreGradeQuery,
  useGetStoreGradeOffersQuery,
  useGetStoreGradeReviewsQuery,
  useGetStoreGradeRatingSummaryQuery,
  useGetStoreTopSellersQuery,
} = api;
