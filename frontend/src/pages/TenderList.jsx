import { useMemo, useState, useEffect } from 'react';
import {
  Table,
  TableHeader,
  TableHead,
  TableRow,
  TableBody,
  TableCell
} from '@/components/ui/table';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter
} from '@/components/ui/dialog';

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select';

import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import {
  Calendar,
  Eye,
  FileText,
  IndianRupee,
  ClipboardList,
  MapPin,
  Clock,
  Building2,
  CheckCircle2,
  XCircle,
  ArrowRight,
  Plus
} from 'lucide-react';

import ControlsPanel from '@/components/tms/ControlsPanel';
import { useCreateTender, useGetAllTenderByDoc } from '@/hooks/useTender';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';

import { TablePagination } from '@/components/tms/TablePagination';
import { StatusBadge } from '@/components/tms/StatusBadge';
import { Link } from 'react-router-dom';
import { BASE_FRONTEND } from '@/utils/constants';
import { useToast } from '@/hooks/useToast';
import { useCheckPermission, useGetConfig } from '@/hooks/useAuth';
import { useForm, Controller } from 'react-hook-form';

/* ===================== CONSTANTS ===================== */

const ICON = 'w-3.5 h-3.5 flex-shrink-0';
const FONT_SIZE = 'text-xs';
const LABEL_SIZE = 'text-xs';

/* ===================== HELPERS ===================== */

const formatCurrency = (value) =>
  value
    ? new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        maximumFractionDigits: 0
      }).format(value)
    : '-';

const formatDate = (dateString) => {
  if (!dateString) return '-';
  const d = new Date(dateString);
  if (isNaN(d)) return '-';
  return d.toLocaleString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  });
};

/* ===================== DATAROW (VARIANT-BASED) ===================== */

const VARIANTS = {
  default: { icon: 'text-slate-500', value: 'text-slate-700' },
  success: { icon: 'text-green-600', value: 'text-green-700 font-semibold' },
  danger: { icon: 'text-red-600', value: 'text-red-700 font-semibold' },
  warning: { icon: 'text-orange-600', value: 'text-orange-600 font-bold' },
  info: { icon: 'text-indigo-600', value: 'text-indigo-700 font-semibold' }
};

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

  const trimmed = value.trim();

  /* ==============================
     NUMBER PARSING
  ============================== */
  if (options.parseNumbers) {
    if (/^[₹$€£]/.test(trimmed)) {
      return value;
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
        return obj;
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

  return value;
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
  const parsedValue =
    typeof rawValue === 'string' &&
    (rawValue.startsWith('[') || rawValue.startsWith('{') || rawValue.includes(':'))
      ? parseStructuredString(rawValue)
      : rawValue;

  if (
    parsedValue === null ||
    parsedValue === undefined ||
    parsedValue === '' ||
    parsedValue === '-'
  ) {
    return true;
  }

  if (Array.isArray(parsedValue)) {
    if (parsedValue.length === 0) return true;
    return parsedValue.every(isEmptyValue);
  }

  if (typeof parsedValue === 'object') {
    const values = Object.values(parsedValue);
    if (values.length === 0) return true;
    return values.every(isEmptyValue);
  }

  return false;
};

const RenderValue = ({ value, noWrap }) => {
  // STRING / NUMBER / BOOLEAN
  if (typeof value === 'string' || typeof value === 'number' || typeof value === 'boolean') {
    return <span className={noWrap ? 'whitespace-nowrap' : 'break-words'}>{String(value)}</span>;
  }

  // ARRAY (supports nested automatically)
  if (Array.isArray(value)) {
    const items = value.filter((v) => !isEmptyValue(v));

    return (
      <ul className="list-disc pl-4 space-y-0.5">
        {items.map((item, idx) => (
          <li key={idx}>
            <RenderValue value={item} />
          </li>
        ))}
      </ul>
    );
  }

  // OBJECT
  if (typeof value === 'object' && value !== null) {
    const entries = Object.entries(value).filter(([, v]) => !isEmptyValue(v));

    return (
      <div className="space-y-0.5 pl-2 border-l border-slate-200">
        {entries.map(([key, val]) => (
          <div key={key} className="flex gap-1">
            <span className="font-medium text-slate-600">{key}:</span>
            <RenderValue value={val} />
          </div>
        ))}
      </div>
    );
  }

  return null;
};

const DataRow = ({
  label,
  value,
  icon: Icon,
  variant = 'default',
  emptyText = 'Not filled',
  noWrap = false
}) => {
  const styles = VARIANTS[variant] || VARIANTS.default;
  const isEmpty = isEmptyValue(value);

  return (
    <div className="flex items-start gap-2 py-1">
      {Icon && <Icon className={`${ICON} mt-0.5 ${styles.icon}`} />}

      <div className="flex-1 min-w-0">
        <span className={`${LABEL_SIZE} font-medium text-slate-500`}>{label}:</span>

        <div
          className={`
            ${FONT_SIZE}
            mt-0.5
            ${isEmpty ? 'text-slate-400 italic' : styles.value}
          `}>
          {isEmpty ? emptyText : <RenderValue value={value} noWrap={noWrap} />}
        </div>
      </div>
    </div>
  );
};

/* ===================== BOOL CHECK ===================== */

const BoolCheck = ({ value, label }) => {
  const isEmpty = value === null || value === undefined;

  return (
    <div className="flex items-center gap-1.5 py-0.5">
      {isEmpty ? (
        <span className="text-xs text-slate-400 italic">Not filled</span>
      ) : value ? (
        <CheckCircle2 className={`${ICON} text-green-600`} />
      ) : (
        <XCircle className={`${ICON} text-slate-400`} />
      )}
      <span className={`${FONT_SIZE} ${value ? 'text-green-700 font-medium' : 'text-slate-500'}`}>
        {label}
      </span>
    </div>
  );
};

/* ===================== FULL AUTO COLUMN ENGINE ===================== */

const TABLE_SCHEMA = [
  {
    key: 'id',
    label: 'Tender ID',
    width: 'w-[120px]',
    render: (t) => (
      <>
        <Link
          to={`${BASE_FRONTEND}/tender/tender-detail/${t.tender_id}`}
          className="text-xs text-indigo-600 font-bold">
          {t.tender_id}
        </Link>

        <div className="text-xs text-slate-500 break-all">{t.tender_number}</div>
      </>
    )
  },

  /* ================= BASIC ================= */

  {
    key: 'basic',
    label: 'Basic Information',
    width: 'w-[350px]',
    render: (t) => (
      <>
        <DataRow icon={FileText} label="Title" value={t.title} variant="info" />
        <DataRow icon={Building2} label="Issuing" value={t.issuing_body} />
        <DataRow icon={FileText} label="Portal" value={t.source_portal} noWrap />
        <DataRow icon={FileText} label="Description" value={t.description} />
      </>
    )
  },

  {
    key: 'status',
    label: 'Status',
    width: 'w-[90px]',
    render: (t) => <StatusBadge status={t.status} />
  },

  /* ================= TIMELINE ================= */

  {
    key: 'timeline',
    label: 'Timeline',
    width: 'w-[180px]',
    render: (t) => (
      <>
        <DataRow
          icon={Clock}
          label="Opening"
          value={formatDate(t.opening_date)}
          variant="success"
          noWrap
        />
        <DataRow
          icon={Clock}
          label="Closing"
          value={formatDate(t.closing_date)}
          variant="danger"
          noWrap
        />
      </>
    )
  },

  /* ================= FINANCIAL ================= */

  {
    key: 'financial',
    label: 'Financial Values',
    width: 'w-[170px]',
    render: (t) => (
      <>
        <DataRow
          icon={IndianRupee}
          label="EMD"
          value={formatCurrency(t.emd_value)}
          variant="info"
        />
        <DataRow
          icon={IndianRupee}
          label="Tender"
          value={formatCurrency(t.tender_value)}
          variant="info"
        />
        <BoolCheck value={t.value_derived_through_emd} label="EMD Derived" />
      </>
    )
  },

  /* ================= LOCATION ================= */

  {
    key: 'location',
    label: 'Location',
    width: 'w-[280px]',
    render: (t) => (
      <>
        <DataRow icon={MapPin} label="Address" value={t.address} />
        <DataRow icon={MapPin} label="State" value={t.state} />
        <DataRow icon={MapPin} label="Pin" value={t.pincode} noWrap />
      </>
    )
  },

  /* ================= DELIVERY ================= */

  {
    key: 'delivery',
    label: 'Delivery',
    width: 'w-[260px]',
    render: (t) => (
      <>
        <DataRow icon={MapPin} label="Location" value={t.location_of_delivery} />
        <DataRow icon={Clock} label="Timeline" value={t.delivery_timeline} variant="warning" />
      </>
    )
  },

  /* ================= CRITERIA ================= */

  {
    key: 'criteria',
    label: 'Financial Criteria',
    width: 'w-[320px]',
    render: (t) => (
      <>
        <DataRow
          icon={IndianRupee}
          label="Min Turnover"
          value={formatCurrency(t.minimum_turnover)}
        />
        <DataRow icon={IndianRupee} label="Profit" value={t.profitability_bidder} />
        <DataRow icon={FileText} label="Other" value={deepParse(t.other_financial_criteria)} />
        <DataRow icon={IndianRupee} label="Payment" value={deepParse(t.payment_terms)} />
      </>
    )
  },

  /* ================= ELIGIBILITY ================= */

  {
    key: 'eligibility',
    label: 'Eligibility',
    width: 'w-[400px]',
    render: (t) => (
      <>
        <DataRow
          icon={FileText}
          label="Requirements"
          value={deepParse(t.eligibility)} // 🔥 nested parsing here
        />

        <DataRow
          icon={FileText}
          label="Experience"
          value={t.year_of_experience && `${t.year_of_experience} years`}
        />
      </>
    )
  },

  /* ================= PERFORMANCE ================= */

  {
    key: 'performance',
    label: 'Performance',
    width: 'w-[400px]',
    render: (t) => (
      <>
        <DataRow icon={FileText} label="Past Performance" value={deepParse(t.past_performance)} />
        <BoolCheck value={t.oem_collaboration} label="OEM Collab" />
        <DataRow icon={FileText} label="OEM Data" value={deepParse(t.data_points_oem)} />
      </>
    )
  },

  /* ================= PREFERENCES ================= */

  {
    key: 'preferences',
    label: 'Preferences',
    width: 'w-[150px]',
    render: (t) => (
      <>
        <BoolCheck value={t.msme_startup_exemption} label="MSME" />
        <BoolCheck value={t.mii_preference} label="MII Preference" />
        <BoolCheck value={t.cash_rich} label="Cash Rich" />
      </>
    )
  },

  /* ================= DOCUMENTS ================= */

  {
    key: 'documents',
    label: 'Documents Required',
    width: 'w-[320px]',
    render: (t) => (
      <DataRow
        icon={FileText}
        label="Docs"
        value={deepParse(t.documents_required)} // 🔥 nested list fix
      />
    )
  },

  /* ================= PREBID ================= */

  {
    key: 'prebid',
    label: 'Pre-Bid Details',
    width: 'w-[320px]',
    render: (t) => (
      <DataRow icon={FileText} label="Pre-bid" value={deepParse(t.pre_bid_meeting_details)} />
    )
  },

  /* ================= OPERATIONS ================= */

  {
    key: 'operations',
    label: 'Operations',
    width: 'w-[120px]',
    render: (t) => (
      <>
        <BoolCheck value={t.installation} label="Install" />
        <BoolCheck value={t.maintainance} label="Maintain" />
        <BoolCheck value={t.service} label="Service" />
        <BoolCheck value={t.supply} label="Supply" />
      </>
    )
  },

  /* ================= CREATED ================= */

  {
    key: 'created',
    label: 'Created Info',
    width: 'w-[160px]',
    render: (t) => (
      <>
        <DataRow icon={Calendar} label="Created" value={formatDate(t.created_at)} noWrap />
        <DataRow icon={Calendar} label="Updated" value={formatDate(t.updated_at)} noWrap />
      </>
    )
  },

  /* ================= ACTIONS ================= */

  {
    key: 'actions',
    label: 'Actions',
    width: 'w-[130px]',
    render: (t, ctx) => {
      const isDraft = t.status?.toLowerCase() === 'draft';

      return (
        <div className="flex flex-col gap-2">
          <Link to={`${BASE_FRONTEND}/tender/tender-detail/${t.tender_id}`}>
            <Button
              size="sm"
              variant="outline"
              className="w-full bg-indigo-50 hover:bg-indigo-100 text-indigo-700 border-indigo-200 text-xs font-semibold whitespace-nowrap">
              <Eye className={`${ICON} mr-1`} />
              View
            </Button>
          </Link>

          {isDraft && (
            <Button
              size="sm"
              onClick={() => ctx.openForward(t)}
              className="w-full bg-gradient-to-r from-purple-600 to-pink-600 text-white text-xs font-semibold whitespace-nowrap">
              Forward
            </Button>
          )}
        </div>
      );
    }
  }
];

/* ===================== MAIN COMPONENT ===================== */

export default function TenderList() {
  const toast = useToast();
  const [searchTerm, setSearchTerm] = useState('');
  const [filters, setFilters] = useState([]);
  const [sorts, setSorts] = useState([]);
  const [pagination, setPagination] = useState({
    currentPage: 1,
    rowsPerPage: 8
  });

  const [openForward, setOpenForward] = useState(false);
  const [selectedTenderId, setSelectedTenderId] = useState(null);
  const [selectedClosingDate, setSelectedClosingDate] = useState(null);
  const [visibility, setVisibility] = useState('live');

  const {
    control,
    handleSubmit,
    formState: { errors, isSubmitting },
    reset,
    setValue
  } = useForm({
    defaultValues: {
      technical_team: '',
      deadline: ''
    }
  });

  const { data: permission, isLoading: isPermissionLoading } =
    useCheckPermission('create_tender_page');

  const params = useMemo(() => {
    const p = new URLSearchParams();
    p.append('response_type', 'datatable');
    if (searchTerm) p.append('search', searchTerm);
    if (filters.length) p.append('filters', JSON.stringify(filters));
    if (sorts.length) p.append('sort', JSON.stringify(sorts));
    p.append('visibility', visibility);
    p.append('page', pagination.currentPage);
    p.append('rows_per_page', pagination.rowsPerPage);
    return p;
  }, [searchTerm, filters, sorts, pagination, visibility]);

  const { data, isLoading, isError } = useGetAllTenderByDoc(params.toString());
  const { mutate: createTender, isLoading: isCreating } = useCreateTender();
  const tenderList = data?.results || [];
  const totalItems = data?.count || 0;

  const { data: technicalTeamListRaw, isLoading: isTeamLoading } = useGetConfig({
    modelName: 'account_config',
    field: 'role',
    nested: 'TMS_TECHNICAL_ROLES',
    enabled: openForward
  });

  const technicalTeamOptions = useMemo(() => {
    if (!technicalTeamListRaw) return [];
    return Object.keys(technicalTeamListRaw);
  }, [technicalTeamListRaw]);

  const onMoveForword = (formData) => {
    createTender(
      {
        tender_schema_input: selectedTenderId,
        deadline: formData.deadline,
        technical_team: formData.technical_team
      },
      {
        onSuccess: () => {
          setOpenForward(false);
          setSelectedTenderId(null);
          reset();

          toast.success(
            'Tender Moved Successfully for Filling',
            'Your tender has been moved for filling.'
          );
        },
        onError: (error) => {
          toast.error(
            'Error Creating Tender',
            error?.response?.data?.error ||
              error?.message ||
              'Something went wrong while creating the tender.'
          );
        }
      }
    );
  };

  useEffect(() => {
    setPagination((p) => ({
      ...p,
      totalItems,
      totalPages: Math.ceil(totalItems / p.rowsPerPage)
    }));
  }, [totalItems]);

  useEffect(() => {
    if (!openForward) return;
    if (!selectedClosingDate) return;

    const d = new Date(selectedClosingDate);

    if (!isNaN(d)) {
      d.setDate(d.getDate() - 1);
      setValue('deadline', d.toISOString().slice(0, 16));
    }
  }, [selectedClosingDate, openForward]);

  return (
    <div className="max-w-full mx-auto mt-6 px-4">
      <ControlsPanel
        searchTerm={searchTerm}
        setSearchTerm={setSearchTerm}
        filters={filters}
        setFilters={setFilters}
        sortRules={sorts}
        setSortRules={setSorts}
        type="AT"
      />

      <div className="rounded-xl border border-slate-200 bg-white shadow-lg overflow-hidden mt-10">
        <Tabs
          value={visibility}
          onValueChange={(val) => {
            setVisibility(val);
            setPagination((p) => ({ ...p, currentPage: 1 }));
          }}
          className="w-full">
          <TabsList className="bg-slate-50 w-full rounded-none rounded-t-lg border-b">
            <TabsTrigger
              value="live"
              className="
        w-full
        rounded-none rounded-tl-lg
        border border-transparent
        data-[state=active]:border-indigo-600
        data-[state=active]:bg-indigo-50
        data-[state=active]:text-indigo-700
        data-[state=active]:shadow-sm
        transition-all
      ">
              Live
            </TabsTrigger>

            <TabsTrigger
              value="archived"
              className="
        w-full
        rounded-none rounded-tr-lg
        border border-transparent
        data-[state=active]:border-indigo-600
        data-[state=active]:bg-indigo-50
        data-[state=active]:text-indigo-700
        data-[state=active]:shadow-sm
        transition-all
      ">
              Archived
            </TabsTrigger>
          </TabsList>
        </Tabs>

        {/* Header */}
        <div className="px-6 py-4 bg-indigo-600 text-white">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <ClipboardList className="w-5 h-5 flex-shrink-0" />
              <span className="font-bold text-base">Tender Management System</span>
              <span className="bg-white/20 backdrop-blur-sm px-3 py-1 rounded-full text-sm font-semibold">
                {totalItems} Total
              </span>
            </div>
            {!isPermissionLoading && permission && permission.allowed && (
              <Link
                to={`${BASE_FRONTEND}/tender/create-tender`}
                className={`inline-flex text-xs items-center px-4 py-2 rounded-md font-semibold bg-white text-indigo-600 hover:bg-white/90 transition-all `}>
                <Plus className="w-4 h-4 mr-2" />
                Create Tender
              </Link>
            )}
          </div>
        </div>

        {isLoading ? (
          <div className="p-12 text-center">
            <div className="inline-block w-12 h-12 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin"></div>
            <p className="mt-4 text-slate-600 text-sm font-medium">Loading tenders...</p>
          </div>
        ) : isError ? (
          <div className="p-12 text-center">
            <p className="text-red-500 font-bold text-base">Failed to load tenders</p>
            <p className="text-slate-600 mt-2 text-sm">Please try again later</p>
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <Table className="table-fixed w-full min-w-[2600px]">
                <TableHeader>
                  <TableRow className="bg-slate-100 border-b-2 border-indigo-200">
                    {TABLE_SCHEMA.map((col) => (
                      <TableHead key={col.key} className={col.width}>
                        <span className="text-xs font-bold text-slate-700">{col.label}</span>
                      </TableHead>
                    ))}
                  </TableRow>
                </TableHeader>

                <TableBody>
                  {tenderList.map((t) => (
                    <TableRow key={t.id} className="border-b hover:bg-indigo-50/30">
                      {TABLE_SCHEMA.map((col) => (
                        <TableCell key={col.key}>
                          {col.render(t, {
                            openForward: (t) => {
                              setSelectedTenderId(t.tender_id);
                              setSelectedClosingDate(t.closing_date);
                              setOpenForward(true);
                            }
                          })}
                        </TableCell>
                      ))}
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>

            <div className="border-t bg-slate-50 px-6 py-4">
              <TablePagination
                pagination={pagination}
                setPage={(page) => setPagination((p) => ({ ...p, currentPage: page }))}
              />
            </div>
          </>
        )}
      </div>
      <Dialog open={openForward} onOpenChange={setOpenForward}>
        <DialogContent className="sm:max-w-[420px]">
          <form onSubmit={handleSubmit(onMoveForword)}>
            <DialogHeader>
              <DialogTitle className="text-base font-bold text-indigo-700">
                Create Tender Workflow
              </DialogTitle>
            </DialogHeader>

            <div className="space-y-4 py-2">
              {/* Tender ID */}
              <div className="space-y-1">
                <Label className="text-xs font-semibold text-slate-600">Tender ID</Label>
                <Input
                  value={selectedTenderId || ''}
                  disabled
                  className="text-sm font-bold tracking-wide"
                />
              </div>

              {/* Closing Date */}
              <div className="space-y-1">
                <Label className="text-xs font-semibold text-slate-600">Tender Closing Date</Label>

                <Input
                  value={
                    selectedClosingDate
                      ? new Date(selectedClosingDate).toLocaleString('en-IN', {
                          day: '2-digit',
                          month: 'short',
                          year: 'numeric',
                          hour: '2-digit',
                          minute: '2-digit'
                        })
                      : '—'
                  }
                  disabled
                  className="text-sm text-slate-600 bg-slate-50"
                />
              </div>

              {/* Technical Team */}
              <div className="space-y-1">
                <Label className="text-xs font-semibold text-slate-600">Technical Team</Label>

                <Controller
                  name="technical_team"
                  control={control}
                  rules={{ required: 'Technical Team is required' }}
                  render={({ field }) => (
                    <Select value={field.value} onValueChange={field.onChange}>
                      <SelectTrigger
                        className={`text-sm ${errors.technical_team ? 'border-red-500' : ''}`}>
                        <SelectValue placeholder="Select Technical Team" />
                      </SelectTrigger>

                      <SelectContent>
                        {technicalTeamOptions.map((team) => (
                          <SelectItem key={team} value={team}>
                            {team}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  )}
                />

                {errors.technical_team && (
                  <p className="text-red-500 text-xs">{errors.technical_team.message}</p>
                )}
              </div>

              {/* Deadline */}
              <div className="space-y-1">
                <Label className="text-xs font-semibold text-slate-600">Workflow Deadline</Label>

                <Controller
                  name="deadline"
                  control={control}
                  rules={{ required: 'Deadline is required' }}
                  render={({ field }) => (
                    <Input
                      type="datetime-local"
                      {...field}
                      className={`text-sm ${errors.deadline ? 'border-red-500' : ''}`}
                    />
                  )}
                />

                {errors.deadline && (
                  <p className="text-red-500 text-xs">{errors.deadline.message}</p>
                )}
              </div>
            </div>

            <DialogFooter className="flex gap-2">
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => setOpenForward(false)}>
                Cancel
              </Button>

              <Button
                type="submit"
                size="sm"
                disabled={isCreating}
                className="bg-indigo-600 hover:bg-indigo-700 text-white">
                {isCreating ? 'Creating…' : 'Create Workflow'}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
}
