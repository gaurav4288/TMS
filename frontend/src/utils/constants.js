import { IndianRupee } from 'lucide-react';
import { snakeToPascalCase } from './utils';

export const GET_CONFIG_URL = ({ modelName, field, nested = null }) =>
  `/internal_services/config/get_config_params/?config_name=${modelName}&config_field=${field}&nested=${nested}`;

export const BASE_URL_TENDER = '/tender_management_system';
export const BASE_FRONTEND = '/frontend';

export const GET_UPLOAD_DOCUMENT_URL = (fieldName, documentId, appName) =>
  `/internal_services/upload_documents_to_local/${appName}/${fieldName}/${documentId}/`;
export const GET_DELETE_DOCUMENT_URL = (fieldName, documentId, documentName, appName) =>
  `/internal_services/delete_documents_from_local/${appName}/${fieldName}/${documentId}/${documentName}/`;

export const FIELD_TYPE_MAP = [
  'Text',
  'Date',
  'Boolean',
  'Number',
  'Link',
  'File',
  'Textarea',
  'Dynamic Table'
];
export const DATA_TYPES = Object.freeze({
  ARRAY: 'array',
  BOOLEAN: 'boolean',
  DATE: 'date',
  NUMBER: 'number',
  OBJECT: 'object',
  STRING: 'string'
});
export const CHART_TYPES = {
  DOT: 'Marker',
  LINE: 'Line',
  LINE_AND_DOT: 'Line And Marker',
  BAR: 'Bar',
  HISTOGRAM: 'Histogram'
};

export const DEFAULT_BIN_SIZE = 100;

export const DATE_MAX = '9999-12-31T23:59';

// User-related URLs
export const GET_USER_NOTIFICATIONS = '/internal_services/notifications/get_user_notifications/';
export const MARK_NOTIFICATION_AS_READ =
  '/internal_services/notifications/mark_notification_as_read/';
export const GET_USERS_BY_IDS = (queryArray) =>
  `/taskform/getUserByIds/?ids=${queryArray ? encodeURIComponent(JSON.stringify(queryArray)) : []}`;

// Feedback-related URLs
export const SUBMIT_FEEDBACK = '/taskform/feedback/';
export const GET_ALL_FEEDBACKS = '/taskform/allFeedbacks/';

export const GET_DETAILS_FROM_ID_URL = ({ modelName, id }) =>
  `/internal_services/api/get_form_data/?model_name=${modelName}&form_id=${id}`;

export const GET_SEARCH_LINKED_FIELD_URL = ({
  searchApi,
  val,
  searchFields = [],
  retrieveFields = [],
  filters = {},
  sortBy = ''
}) => {
  const params = new URLSearchParams({
    model_name: searchApi,
    search: val,
    search_fields: JSON.stringify(searchFields),
    retrieve_fields: JSON.stringify(retrieveFields)
  });

  if (sortBy) {
    params.append('sort_by', sortBy);
  }

  Object.entries(filters).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      if (Array.isArray(value)) {
        value.forEach((item) => params.append(key, item));
      } else {
        params.append(key, value);
      }
    }
  });

  return `/internal_services/api/search_linked_fields/?${params.toString()}`;
};

export const GET_DOWNLOAD_DATA_URL = (modelName, fileType, filters = '') =>
  `/chakr_app/download_data_table/${modelName}/${fileType}?${
    filters ? encodeURIComponent('filters=' + JSON.stringify(filters)) : ''
  }`;

export const DATA_VIEW_TABLES_URL = ({ modelName, pageNo, rowsPerPage, sortBy, filters }) => {
  if (!modelName) return null;
  return `/internal_services/api/view_tables/get_model_data/?model_name=${modelName}&page=${pageNo}&rows_per_page=${rowsPerPage}&sort_by=${sortBy}&filters=${
    filters ? encodeURIComponent(JSON.stringify(filters)) : []
  }`;
};

// src/config/tenderFormFields.js

export const SOURCE_PORTALS = [
  'GeM (Government e-Marketplace)',
  'CPPP (Central Public Procurement Portal)',
  'IREPS (Railways Procurement)',
  'UP e-Tenders',
  'Punjab eProcurement',
  'MP eProcurement',
  'Maharashtra e-Tenders',
  'Rajasthan eProcurement',
  'BSNL Tenders',
  'ONGC Tenders',
  'NTPC Tenders',
  'Defence eProc',
  'Coal India Tenders'
];

export const TENDER_FIELDS = [
  // ===== Basic Information =====
  { name: 'title', label: 'Tender Title', type: 'text' },
  { name: 'tender_number', label: 'Tender Number', type: 'text' },
  { name: 'issuing_body', label: 'Issuing Authority', type: 'text' },
  { name: 'source_portal', label: 'Source Portal', type: 'select', options: SOURCE_PORTALS },

  // ===== Timeline & Delivery =====
  { name: 'opening_date', label: 'Opening Date', type: 'datetime' },
  { name: 'closing_date', label: 'Closing Date', type: 'datetime' },
  { name: 'location_of_delivery', label: 'Delivery Location', type: 'text' },
  { name: 'delivery_timeline', label: 'Delivery Timeline', type: 'text' },

  // ===== Location Details =====
  { name: 'location', label: 'Location', type: 'address_india' },

  // ===== Financial Details =====
  { name: 'emd_value', label: 'EMD Value', type: 'number' },
  { name: 'tender_value', label: 'Tender Value', type: 'number' },
  {
    name: 'value_derived_through_emd',
    label: 'Value Derived Through EMD',
    type: 'checkbox'
  },
  { name: 'minimum_turnover', label: 'Minimum Turnover', type: 'text' },
  { name: 'profitability_bidder', label: 'Profitability Criteria', type: 'textarea' },
  {
    name: 'other_financial_criteria',
    label: 'Other Financial Criteria',
    type: 'textarea'
  },
  { name: 'payment_terms', label: 'Payment Terms', type: 'textarea' },

  // ===== Eligibility & Performance =====
  { name: 'eligibility', label: 'Eligibility', type: 'textarea' },
  { name: 'year_of_experience', label: 'Years of Experience', type: 'number' },
  { name: 'past_performance', label: 'Past Performance', type: 'textarea' },
  { name: 'oem_collaboration', label: 'OEM Collaboration', type: 'checkbox' },
  { name: 'data_points_oem', label: 'OEM Data Points', type: 'textarea' },

  // ===== Preferences & Operations Scope =====
  { name: 'msme_startup_exemption', label: 'MSME / Startup Exemption', type: 'checkbox' },
  { name: 'mii_preference', label: 'MII Preference', type: 'checkbox' },
  { name: 'cash_rich', label: 'Cash Rich', type: 'checkbox' },
  { name: 'existing_supply_chain', label: 'Existing Supply Chain', type: 'checkbox' },
  { name: 'installation', label: 'Installation', type: 'checkbox' },
  { name: 'maintainance', label: 'Maintenance', type: 'checkbox' },
  { name: 'service', label: 'Service', type: 'checkbox' },
  { name: 'supply', label: 'Supply', type: 'checkbox' },

  // ===== Documents & Pre-Bid =====
  { name: 'documents_required', label: 'Documents Required', type: 'textarea' },
  { name: 'pre_bid_meeting_details', label: 'Pre-bid Meeting Details', type: 'textarea' }
];

export const TENDER_STAGES = [
  { key: 'tender_checklist', label: 'Tender Checklist' },
  { key: 'tender_technical', label: 'Tender Technical' },
  { key: 'customer_connection', label: 'Customer Connection' },
  { key: 'tender_supply_chain', label: 'Supply Chain' },
  { key: 'price_filling', label: 'Price & Filling' },
  { key: 'final_submission', label: 'Final Submission' }
];

export const TENDER_STATUS_DT = ['draft', 'in_progress', 'rejected', 'submitted'];
export const TENDER_STATUS_AT = ['draft', 'forwarded'];

export const SORT_FIELDS_DT = [
  { id: 'title', label: 'Title' },
  { id: 'tender_number', label: 'Tender Number' },
  { id: 'status', label: 'Status' },
  { id: 'source_portal', label: 'Source Portal' },
  { id: 'location', label: 'Location' },
  { id: 'opening_date', label: 'Opening Date' },
  { id: 'closing_date', label: 'Closing Date' },
  { id: 'deadline', label: 'Deadline' },
  { id: 'created_at', label: 'Created At' }
];

export const FILTER_FIELDS_DT = [
  { id: 'title', label: 'Title', type: 'string' },
  { id: 'tender_number', label: 'Tender Number', type: 'string' },

  {
    id: 'source_portal',
    label: 'Source Portal',
    type: 'choice',
    choices: SOURCE_PORTALS.map((p) => ({ label: p, value: p }))
  },

  { id: 'location', label: 'Location', type: 'string' },

  {
    id: 'status',
    label: 'Status',
    type: 'choice',
    choices: TENDER_STATUS_DT.map((s) => ({
      label: snakeToPascalCase(s),
      value: s
    }))
  },

  { id: 'opening_date', label: 'Opening Date', type: 'date' },
  { id: 'closing_date', label: 'Closing Date', type: 'date' },
  { id: 'deadline', label: 'Deadline', type: 'date' },
  { id: 'created_at', label: 'Created At', type: 'date' }
];

export const SORT_FIELDS_AT = [
  { id: 'title', label: 'Title' },
  { id: 'tender_number', label: 'Tender Number' },
  { id: 'status', label: 'Status' },
  { id: 'source_portal', label: 'Source Portal' },
  { id: 'location', label: 'Location' },
  { id: 'opening_date', label: 'Opening Date' },
  { id: 'closing_date', label: 'Closing Date' },
  { id: 'deadline', label: 'Deadline' },
  { id: 'created_at', label: 'Created At' }
];

export const FILTER_FIELDS_AT = [
  { id: 'title', label: 'Title', type: 'string' },
  { id: 'tender_number', label: 'Tender Number', type: 'string' },

  {
    id: 'source_portal',
    label: 'Source Portal',
    type: 'choice',
    choices: SOURCE_PORTALS.map((p) => ({ label: p, value: p }))
  },

  { id: 'location', label: 'Location', type: 'string' },

  {
    id: 'status',
    label: 'Status',
    type: 'choice',
    choices: TENDER_STATUS_AT.map((s) => ({
      label: snakeToPascalCase(s),
      value: s
    }))
  },

  { id: 'opening_date', label: 'Opening Date', type: 'date' },
  { id: 'closing_date', label: 'Closing Date', type: 'date' },
  { id: 'deadline', label: 'Deadline', type: 'date' },
  { id: 'created_at', label: 'Created At', type: 'date' }
];
