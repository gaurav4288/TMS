import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Edit, Save, X, FileText, User, Calendar, Brain, Sparkles } from 'lucide-react';
import { snakeToPascalCase } from '@/utils/utils';

import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';

import {
  useGenerateMindMap,
  useGetTenderDetailById,
  useUpdateTenderDetail
} from '@/hooks/useTender';
import { BASE_FRONTEND } from '@/utils/constants';

/* =========================================================
   CONFIG
========================================================= */

// Read-only fields (never editable)
const READ_ONLY_FIELDS = [
  'tender_id',
  'status',
  'created_by',
  'updated_by',
  'created_at',
  'updated_at'
];

// Section grouping (ONLY for layout)
const SECTIONS = {
  'Basic Information': ['description', 'issuing_body', 'source_portal'],

  'Timeline & Delivery': [
    'closing_date',
    'location_of_delivery',
    'delivery_timeline'
  ],

  'Location Details': ['address','state', 'pincode'],

  'Financial Details': [
    'emd_value',
    'tender_value',
    'value_derived_through_emd',
    'minimum_turnover',
    'profitability_bidder',
    'other_financial_criteria',
    'payment_terms'
  ],

  'Eligibility & Performance': [
    'eligibility',
    'year_of_experience',
    'past_performance',
    'oem_collaboration',
    'data_points_oem'
  ],

  'Preferences & Operations Scope': [
    'msme_startup_exemption',
    'mii_preference',
    'cash_rich',
    'installation',
    'maintainance',
    'service',
    'supply'
  ],

  'Documents & Pre-Bid': ['documents_required', 'pre_bid_meeting_details']
};

/* =========================================================
   HELPERS
========================================================= */

const toDateTimeLocal = (v) => {
  if (!v) return '';
  const d = new Date(v);
  if (isNaN(d)) return '';
  const pad = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(
    d.getHours()
  )}:${pad(d.getMinutes())}`;
};

const formatLabel = (key) => key.replace(/_/g, ' ').replace(/\b\w/g, (l) => l.toUpperCase());

const removeGeoCoordinates = (text) => {
  if (typeof text !== 'string') return text;

  return text
    .replace(/\(\s*Latitude\s*:[\s\S]*?\s+and\s+Longitude\s*:[\s\S]*?\)/gi, '')
    .replace(/\s{2,}/g, ' ')
    .trim();
};



const isBoolean = (v) => typeof v === 'boolean';

const sanitizePayload = (form) => {
  const payload = {};
  Object.entries(form).forEach(([k, v]) => {
    payload[k] = v === '' ? null : v;
  });
  return payload;
};

const formatDate = (dateString) => {
  if (!dateString) return '-';
  const d = new Date(dateString);
  if (isNaN(d)) return '-';
  return d.toLocaleString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  });
};

const getUserName = (userObj) => {
  if (!userObj) return '-';
  if (typeof userObj === 'string') return userObj;
  if (userObj.first_name || userObj.last_name) {
    return `${userObj.first_name || ''} ${userObj.last_name || ''}`.trim();
  }
  return userObj.username || userObj.email || userObj.id || '-';
};


/* =========================================================
   HELPERS (Add these at the top with other helpers)
========================================================= */

const parseStructuredString = (
  value,
  options = {
    parseNumbers: true,
    parseJSON: true,
    parseKeyValue: true,
    parseCommaList: true
  }
) => {
  if (typeof value !== 'string') return value;

  const sanitizedValue = removeGeoCoordinates(value);
  const trimmed = sanitizedValue.trim();

  /* ==============================
     NUMBER PARSING
  ============================== */
  if (options.parseNumbers) {
    if (/^[₹$€£]/.test(trimmed)) {
      return sanitizedValue;
    }

    const numericCandidate = trimmed.replace(/,/g, '');

    if (/^-?\d+(\.\d+)?$/.test(numericCandidate)) {
      return Number(numericCandidate);
    }
  }

  /* ==============================
     JSON STRUCTURE
  ============================== */
  if (
    options.parseJSON &&
    ((trimmed.startsWith('[') && trimmed.endsWith(']')) ||
      (trimmed.startsWith('{') && trimmed.endsWith('}')))
  ) {
    try {
      const jsonLike = trimmed
        .replace(/'/g, '"')
        .replace(/\bNone\b/g, 'null')
        .replace(/\bTrue\b/g, 'true')
        .replace(/\bFalse\b/g, 'false');

      return JSON.parse(jsonLike);
    } catch {}
  }

  /* ==============================
     KEY VALUE PARSE
  ============================== */
  if (options.parseKeyValue && trimmed.includes(':') && trimmed.includes(',')) {
    try {
      const segments = trimmed.split(',').map((s) => s.trim());

      const obj = {};
      let currentKey = null;
      let currentValue = [];

      for (const segment of segments) {
        const colonIndex = segment.indexOf(':');

        if (colonIndex !== -1) {
          if (currentKey !== null) {
            obj[currentKey] = currentValue.join(', ');
          }

          currentKey = segment.substring(0, colonIndex).trim();
          const val = segment.substring(colonIndex + 1).trim();
          currentValue = val ? [val] : [];
        } else if (currentKey) {
          currentValue.push(segment);
        }
      }

      if (currentKey !== null) {
        obj[currentKey] = currentValue.join(', ');
      }

      if (Object.keys(obj).length >= 2) {
        const entries = Object.entries(obj).filter(([key, val]) => key && val);

        const looksLikeStructuredData =
          entries.length >= 2 &&
          entries.every(([key, val]) => {
            const wordCount = key.split(/\s+/).filter(Boolean).length;
            const keyTooLong = key.length > 45 || wordCount > 7;
            const looksLikeSentence = /[.?!]/.test(key);
            const valueTooShort = String(val).trim().length < 2;

            return !keyTooLong && !looksLikeSentence && !valueTooShort;
          });

        if (looksLikeStructuredData) {
          return Object.fromEntries(entries);
        }
      }
    } catch {}
  }

  /* ==============================
   SAFE COMMA LIST (SMART VERSION)
============================== */

  if (options.parseCommaList && trimmed.includes(',') && !trimmed.includes(':')) {
    const items = trimmed
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);

    const commaCount = (trimmed.match(/,/g) || []).length;

    // NEW SAFETY RULES
    const minItems = options.minItems ?? 3;
    const maxItemLength = options.maxItemLength ?? 60; // average item should be short
    const maxTotalLength = options.maxTotalLength ?? 200;

    const averageLength = items.reduce((acc, i) => acc + i.length, 0) / items.length;

    const looksLikeSentence = trimmed.length > maxTotalLength || averageLength > maxItemLength;

    if (commaCount >= 2 && items.length >= minItems && !looksLikeSentence) {
      return items;
    }
  }

  return sanitizedValue;
};

function deepParse(value, options) {
  const parsed = parseStructuredString(value, options);

  if (Array.isArray(parsed)) {
    return parsed.map((v) => deepParse(v, options));
  }

  if (typeof parsed === 'object' && parsed !== null) {
    const obj = {};

    for (const key in parsed) {
      obj[key] = deepParse(parsed[key], options);
    }

    return obj;
  }

  return parsed;
}

const isEmptyValue = (rawValue) => {
  const value = parseStructuredString(rawValue);
  if (value === null || value === undefined || value === '' || value === '-') {
    return true;
  }
  if (Array.isArray(value)) {
    if (value.length === 0) return true;
    return value.every(isEmptyValue);
  }
  if (typeof value === 'object') {
    const values = Object.values(value);
    if (values.length === 0) return true;
    return values.every(isEmptyValue);
  }
  return false;
};

function SmartValue({ value, depth = 0, noWrap }) {
  const parsed = value;

  const indent = depth > 0 ? 'border-l border-slate-200 pl-4 ml-2' : '';

  /* ---------- Primitive ---------- */

  if (typeof parsed === 'string' || typeof parsed === 'number' || typeof parsed === 'boolean') {
    return (
      <span
        className={`text-slate-700 leading-7 ${
          noWrap ? 'whitespace-nowrap' : 'whitespace-pre-wrap wrap-break-word'
        }`}>
        {String(parsed)}
      </span>
    );
  }

  /* ---------- Array ---------- */

  if (Array.isArray(parsed)) {
    return (
      <ul className={`list-disc pl-5 space-y-2 marker:text-slate-400 text-slate-700 ${indent}`}>
        {parsed.map((item, i) => (
          <li key={i}>
            <SmartValue value={item} depth={depth + 1} />
          </li>
        ))}
      </ul>
    );
  }

  /* ---------- Object ---------- */

  if (typeof parsed === 'object' && parsed !== null) {
    return (
      <div className={`space-y-2 ${indent}`}>
        {Object.entries(parsed).map(([k, v]) => (
          <div
            key={k}
            className={`grid grid-cols-1 gap-1 py-1 sm:gap-3 items-start ${
              k.length > 34 ? 'sm:grid-cols-1' : 'sm:grid-cols-[180px_minmax(0,1fr)]'
            }`}>
            <span className="font-medium text-slate-700 whitespace-pre-wrap wrap-break-word">{k}:</span>
            <div className="min-w-0">
              <SmartValue value={v} depth={depth + 1} />
            </div>
          </div>
        ))}
      </div>
    );
  }

  return null;
}

/* =========================================================
   COMPONENT
========================================================= */

export default function TenderDetail() {
  const { id } = useParams();
  const { data: tender, isPending, refetch } = useGetTenderDetailById(id);
  const { mutate: updateStage, isPending: saving } = useUpdateTenderDetail();
  const { mutate: generateMindmap, isPending: isGeneratingMindmap } = useGenerateMindMap();

  const [editMode, setEditMode] = useState(false);
  const [form, setForm] = useState({});
  const [showMindmap, setShowMindmap] = useState(false);

  /* ---------- INIT FORM (AUTO) ---------- */
  useEffect(() => {
    if (!tender) return;

    const next = {};
    Object.entries(tender).forEach(([key, value]) => {
      if (key.endsWith('_date')) {
        next[key] = toDateTimeLocal(value);
      } else if (typeof value === 'object' && value !== null) {
        next[key] = value; // keep objects safe
      } else {
        next[key] = value ?? '';
      }
    });

    setForm(next);
  }, [tender]);

  if (isPending) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 flex items-center justify-center">
        <div className="text-center space-y-4">
          <div className="w-16 h-16 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin mx-auto"></div>
          <p className="text-slate-600 font-medium">Loading tender details...</p>
        </div>
      </div>
    );
  }

  if (!tender) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 flex items-center justify-center">
        <div className="text-center space-y-2">
          <p className="text-2xl font-bold text-red-500">Tender Not Found</p>
          <p className="text-slate-600">The requested tender could not be located.</p>
        </div>
      </div>
    );
  }

  /* ---------- SAVE ---------- */
  const handleSave = () => {
    updateStage(
      { id, data: sanitizePayload(form) },
      {
        onSuccess: () => {
          setEditMode(false);
          refetch();
        }
      }
    );
  };

  const handleGenerateMindmap = () => {
    generateMindmap(
      { id },
      {
        onSuccess: () => {
          refetch(); // so mindmap_json comes
        }
      }
    );
  };

  const savedFiles = Array.isArray(tender?.documents)
    ? tender.documents
    : Array.isArray(tender?.pdf_path)
      ? tender.pdf_path
      : [];

  return (
    <div className="min-h-screen">
      <div className="max-w-7xl mx-auto p-6 space-y-6">
        {/* ================= HEADER ================= */}
        <div className="rounded-2xl bg-indigo-600 p-8 text-white shadow-2xl">
          <div className="flex justify-between items-start gap-4">
            <div className="space-y-3 flex-1">
              <div className="flex items-center gap-3 flex-wrap">
                <div className="bg-white/20 backdrop-blur-sm px-4 py-1.5 rounded-full text-sm font-semibold">
                  {snakeToPascalCase(tender.status)}
                </div>
                <div className="text-sm text-white/80">ID: {tender.tender_id}</div>
              </div>
              <h1 className="text-3xl font-bold leading-tight">{tender.title}</h1>
              <p className="text-white/90 text-base">{tender.issuing_body}</p>
            </div>

            <div className="flex gap-2 flex-shrink-0 flex-wrap">
              {!editMode ? (
                <Button
                  variant="secondary"
                  onClick={() => setEditMode(true)}
                  className="bg-white/20 hover:bg-white/30 backdrop-blur-sm border-white/40 text-white">
                  <Edit size={16} className="mr-2" /> Edit
                </Button>
              ) : (
                <>
                  <Button
                    onClick={handleSave}
                    disabled={saving}
                    className="bg-green-500 hover:bg-green-600 text-white">
                    <Save size={16} className="mr-2" /> {saving ? 'Saving...' : 'Save'}
                  </Button>
                  <Button
                    variant="ghost"
                    onClick={() => setEditMode(false)}
                    className="bg-white/20 hover:bg-white/30 backdrop-blur-sm text-white">
                    <X size={16} className="mr-2" /> Cancel
                  </Button>
                </>
              )}
              {tender.md_text && (
                <Button
                  variant="secondary"
                  onClick={() => window.open(`/document_data_bot/tenders/${id}/preview_pdf/`, '_blank')}
                  className="bg-white/20 hover:bg-white/30 backdrop-blur-sm border-white/40 text-white">
                  <FileText size={16} className="mr-2" /> Preview File
                </Button>
              )}
            </div>
          </div>

          {/* Metadata Bar */}
          <div className="mt-6 pt-6 border-t border-white/20 grid grid-cols-2 md:grid-cols-4 gap-6 text-sm">
            <div className="flex items-center gap-3">
              <User size={18} className="opacity-80 flex-shrink-0" />
              <div>
                <div className="text-white/70 text-xs">Created By</div>
                <div className="font-medium">{getUserName(tender.created_by)}</div>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <Calendar size={18} className="opacity-80 flex-shrink-0" />
              <div>
                <div className="text-white/70 text-xs">Created At</div>
                <div className="font-medium">{formatDate(tender.created_at)}</div>
              </div>
            </div>
            {tender.updated_by && (
              <>
                <div className="flex items-center gap-3">
                  <User size={18} className="opacity-80 flex-shrink-0" />
                  <div>
                    <div className="text-white/70 text-xs">Updated By</div>
                    <div className="font-medium">{getUserName(tender.updated_by)}</div>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <Calendar size={18} className="opacity-80 flex-shrink-0" />
                  <div>
                    <div className="text-white/70 text-xs">Updated At</div>
                    <div className="font-medium">{formatDate(tender.updated_at)}</div>
                  </div>
                </div>
              </>
            )}
          </div>
        </div>

        {/* ================= MINDMAP SECTION ================= */}
        <div className="bg-white border border-slate-200 rounded-2xl shadow-lg overflow-hidden">
          <div className="bg-indigo-600 p-6 flex justify-between items-center">
            <div className="flex items-center gap-3">
              <div className="bg-white/20 p-2 rounded-lg">
                <Brain size={24} className="text-white" />
              </div>
              <div>
                <h2 className="text-white font-bold text-xl">AI Mindmap</h2>
                <p className="text-white/80 text-sm">Visual representation of tender details</p>
              </div>
            </div>
            {/* ACTIONS */}
            <div className="flex gap-3">
              {/* Generate Button */}
              <Button
                onClick={handleGenerateMindmap}
                disabled={isGeneratingMindmap}
                className="bg-white text-indigo-600 hover:bg-white/90 font-semibold disabled:opacity-60 disabled:cursor-not-allowed">
                <Sparkles size={16} className="mr-2" />
                {isGeneratingMindmap ? 'Generating…' : 'Generate Mindmap'}
              </Button>

              {/* Open Mindmap (LINK styled as Button) */}
              {tender.mindmap_json && (
                <Link
                  to={`${BASE_FRONTEND}/tender/mindmap/${id}`}
                  target="_blank"
                  disabled={isGeneratingMindmap}
                  className={`inline-flex items-center px-4 py-2 rounded-md font-semibold bg-white text-indigo-600 hover:bg-white/90 transition-all ${
                    isGeneratingMindmap ? 'opacity-60 pointer-events-none cursor-not-allowed' : ''
                  }`}>
                  <Brain size={16} className="mr-2" />
                  Open Mindmap
                </Link>
              )}
            </div>
          </div>
        </div>

        {/* ================= SAVED FILES ================= */}
        <Section title="Saved Files">
          {savedFiles.length === 0 ? (
            <div className="text-slate-500 text-sm">No files saved for this tender yet.</div>
          ) : (
            <div className="space-y-3">
              {savedFiles.map((file) => (
                <div
                  key={file.document_encoded_name}
                  className="flex items-center justify-between bg-slate-50 border border-slate-200 rounded-lg px-4 py-3"
                >
                  <div className="min-w-0">
                    <div className="font-medium text-slate-800 truncate">{file.document_name}</div>
                    <div className="text-xs text-slate-500">{file.document_encoded_name}</div>
                  </div>
                  <div className="flex items-center gap-3">
                    <a
                      href={file.document_url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-indigo-600 hover:text-indigo-800 font-medium text-sm"
                    >
                      Open
                    </a>
                    <a
                      href={file.document_url}
                      download={file.document_name || undefined}
                      className="text-slate-600 hover:text-slate-800 font-medium text-sm"
                    >
                      Download
                    </a>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Section>

        {/* ================= AUTO SECTIONS ================= */}
        {Object.entries(SECTIONS).map(([section, keys]) => (
          <Section key={section} title={section}>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 auto-rows-min grid-flow-row-dense">
              {keys.map((key) => (
                <AutoField
                  key={key}
                  fieldKey={key}
                  label={formatLabel(key)}
                  value={form[key]}
                  readOnly={READ_ONLY_FIELDS.includes(key)}
                  editMode={editMode}
                  onChange={(v) => setForm({ ...form, [key]: v })}
                />
              ))}
            </div>
          </Section>
        ))}
      </div>
    </div>
  );
}

/* =========================================================
   FIELD RENDERER (SINGLE UI)
========================================================= */

function AutoField({ label, fieldKey, value, onChange, editMode, readOnly }) {
  const lowerLabel = label.toLowerCase();
  const shouldKeepTextLayout =
    fieldKey === 'address' ||
    fieldKey === 'location_of_delivery' ||
    fieldKey === 'eligibility' ||
    lowerLabel.includes('address') ||
    lowerLabel.includes('location') ||
    lowerLabel.includes('eligibility');

  const parsedValue = deepParse(value, {
    parseNumbers: true,
    parseJSON: true,
    parseKeyValue: !shouldKeepTextLayout,
    parseCommaList: !shouldKeepTextLayout
  });
  const isEmpty = isEmptyValue(parsedValue);
  const isDenseValue =
    (Array.isArray(parsedValue) && parsedValue.length >= 12) ||
    (typeof parsedValue === 'object' && parsedValue !== null && Object.keys(parsedValue).length >= 10);
  const [expanded, setExpanded] = useState(false);

  /* =========================
     AUTO COLUMN SPAN (NEW)
  ========================= */

  const shouldSpanFullWidth = (() => {
    // big arrays
    if (Array.isArray(parsedValue)) {
      if (parsedValue.length >= 6) return true;

      const nested = parsedValue.some(
        (v) => Array.isArray(v) || (typeof v === 'object' && v !== null)
      );

      if (nested) return true;
    }

    // objects with many keys
    if (typeof parsedValue === 'object' && parsedValue !== null) {
      const keys = Object.keys(parsedValue);

      if (keys.length >= 2) return true;
    }

    // very long strings
    if (typeof parsedValue === 'string') {
      if (parsedValue.length > 240) return true;
    }

    return false;
  })();

  const wrapperClass = shouldSpanFullWidth ? 'md:col-span-2' : '';
  const shouldAllowCollapse =
    !editMode &&
    !isEmpty &&
    (isDenseValue || (typeof parsedValue === 'string' && parsedValue.length > 700));

  /* =========================
     BOOLEAN
  ========================= */

  if (typeof parsedValue === 'boolean') {
    return (
      <div className={wrapperClass}>
        <Field label={label}>
          {editMode && !readOnly ? (
            <select
              className="w-full border border-slate-300 rounded-lg px-4 py-2.5 focus:ring-2 focus:ring-indigo-500 focus:border-transparent transition-all"
              value={String(parsedValue)}
              onChange={(e) => onChange(e.target.value === 'true')}>
              <option value="true">Yes</option>
              <option value="false">No</option>
            </select>
          ) : (
            <div
              className={`px-4 py-2.5 rounded-lg font-medium ${
                parsedValue ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-600'
              }`}>
              {parsedValue ? '✓ Yes' : '✗ No'}
            </div>
          )}
        </Field>
      </div>
    );
  }

  /* =========================
     ARRAY / OBJECT
  ========================= */

  if (Array.isArray(parsedValue) || (typeof parsedValue === 'object' && parsedValue !== null)) {
    return (
      <div className={wrapperClass}>
        <Field label={label}>
          {editMode && !readOnly ? (
            <Textarea
              value={typeof value === 'string' ? value : JSON.stringify(value, null, 2)}
              onChange={(e) => onChange(e.target.value)}
              className="min-h-[120px] border-slate-300 focus:ring-2 focus:ring-indigo-500 focus:border-transparent font-mono text-sm"
            />
          ) : (
            <>
              <div
                className={`bg-slate-50 px-4 py-2.5 rounded-lg border border-slate-200 min-h-[42px] text-sm leading-7 ${
                  shouldAllowCollapse && !expanded ? 'max-h-80 overflow-hidden' : ''
                } ${isDenseValue && expanded ? 'max-h-[520px] overflow-auto pr-2' : ''}`}>
                {isEmpty ? (
                  <span className="text-slate-400 italic">Not specified</span>
                ) : (
                  <SmartValue value={parsedValue} />
                )}
              </div>
              {shouldAllowCollapse && (
                <button
                  type="button"
                  onClick={() => setExpanded((prev) => !prev)}
                  className="mt-2 text-sm font-medium text-indigo-600 hover:text-indigo-700 transition-colors">
                  {expanded ? 'Show less' : 'Show more'}
                </button>
              )}
            </>
          )}
        </Field>
      </div>
    );
  }

  /* =========================
     NORMAL TEXT
  ========================= */

  const isDateField = fieldKey.endsWith('_date');

  const isLongText =
    lowerLabel.includes('description') ||
    lowerLabel.includes('criteria') ||
    lowerLabel.includes('terms') ||
    lowerLabel.includes('details') ||
    lowerLabel.includes('documents') ||
    lowerLabel.includes('eligibility') ||
    lowerLabel.includes('performance');

  return (
    <div className={wrapperClass}>
      <Field label={label}>
        {editMode && !readOnly ? (
          isLongText ? (
            <Textarea
              value={value || ''}
              onChange={(e) => onChange(e.target.value)}
              className="min-h-[120px] border-slate-300 focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
            />
          ) : (
            <Input
              type={isDateField ? 'datetime-local' : 'text'}
              value={value || ''}
              onChange={(e) => onChange(e.target.value)}
              className="border-slate-300 focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
            />
          )
        ) : (
          <>
            <div
              className={`bg-slate-50 px-4 py-2.5 rounded-lg border border-slate-200 min-h-[42px] text-sm leading-7 text-slate-700 whitespace-pre-wrap wrap-break-word ${
                shouldAllowCollapse && !expanded ? 'max-h-72 overflow-hidden' : ''
              } ${shouldAllowCollapse && expanded ? 'max-h-[520px] overflow-auto pr-2' : ''}`}>
              {isEmpty ? (
                <span className="text-slate-400 italic">Not specified</span>
              ) : isDateField ? (
                formatDate(value)
              ) : (
                <SmartValue value={parsedValue} />
              )}
            </div>
            {shouldAllowCollapse && (
              <button
                type="button"
                onClick={() => setExpanded((prev) => !prev)}
                className="mt-2 text-sm font-medium text-indigo-600 hover:text-indigo-700 transition-colors">
                {expanded ? 'Show less' : 'Show more'}
              </button>
            )}
          </>
        )}
      </Field>
    </div>
  );
}

function Section({ title, children }) {
  return (
    <div className="bg-white border border-slate-200 rounded-2xl shadow-lg overflow-hidden hover:shadow-xl transition-shadow">
      <div className="bg-linear-to-r from-indigo-50 to-purple-50 px-6 py-4 border-b border-slate-200">
        <h2 className="text-indigo-700 font-bold text-lg">{title}</h2>
      </div>
      <div className="p-6">{children}</div>
    </div>
  );
}

function Field({ label, children }) {
  return (
    <div className="space-y-2">
      <label className="text-slate-600 text-sm font-medium block">{label}</label>
      {children}
    </div>
  );
}
