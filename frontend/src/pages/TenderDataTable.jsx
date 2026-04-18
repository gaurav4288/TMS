import { useMemo, useState, useEffect } from 'react';

import {
  Table,
  TableHeader,
  TableHead,
  TableRow,
  TableBody,
  TableCell
} from '@/components/ui/table';

import { Calendar, FileText, IndianRupee, ClipboardList, MapPin, Clock } from 'lucide-react';

import ControlsPanel from '@/components/tms/ControlsPanel';
import { useGetAllTender } from '@/hooks/useTender';
import { extractStageSummary, StageDataDialog } from '@/components/tms/stageRenderer';
import { TablePagination } from '@/components/tms/TablePagination';
import { StatusBadge } from '@/components/tms/StatusBadge';
import { Link } from 'react-router-dom';
import { BASE_FRONTEND } from '@/utils/constants';

/* ===================== UI CONSTANTS ===================== */

const ICON = 'w-3.5 h-3.5 flex-shrink-0';
const FONT_SIZE = 'text-xs';
const LABEL_SIZE = 'text-xs';

/* ===================== VARIANTS ===================== */

const VARIANTS = {
  default: { icon: 'text-slate-500', value: 'text-slate-700' },
  success: { icon: 'text-green-600', value: 'text-green-700 font-semibold' },
  danger: { icon: 'text-red-600', value: 'text-red-700 font-semibold' },
  warning: { icon: 'text-orange-600', value: 'text-orange-600 font-bold' },
  info: { icon: 'text-indigo-600', value: 'text-indigo-700 font-semibold' }
};

/* ===================== HEADER CONFIG ===================== */

const HEADERS = [
  { key: 'id', label: 'Tender ID', width: 'w-[120px]' },
  { key: 'basic', label: 'Basic Information', width: 'w-[350px]' },
  { key: 'status', label: 'Status', width: 'w-[90px]' },
  { key: 'timeline', label: 'Timeline', width: 'w-[180px]' },
  { key: 'location', label: 'Location', width: 'w-[280px]' },
  { key: 'financial', label: 'Financial Values', width: 'w-[170px]' },
  { key: 'checklist', label: 'Checklist', width: 'w-[240px]' },
  { key: 'technical', label: 'Technical', width: 'w-[240px]' },
  { key: 'customerConnection', label: 'Customer Connection', width: 'w-[240px]' },
  { key: 'supplyChain', label: 'Supply Chain', width: 'w-[240px]' },
  { key: 'priceFilling', label: 'Price Filling', width: 'w-[240px]' },
  { key: 'finalSubmission', label: 'Final Submission', width: 'w-[240px]' },
  { key: 'created', label: 'Created Info', width: 'w-[160px]' }
];

/* ===================== DATAROW ===================== */

const DataRow = ({
  label,
  value,
  icon: Icon,
  variant = 'default',
  emptyText = 'Not filled',
  noWrap = false
}) => {
  const isEmpty =
    value === null ||
    value === undefined ||
    value === '' ||
    value === '-' ||
    (Array.isArray(value) && value.length === 0);

  const styles = VARIANTS[variant];

  return (
    <div className="flex items-start gap-2 py-0.5">
      {Icon && <Icon className={`${ICON} mt-0.5 ${styles.icon}`} />}
      <div className="flex-1 min-w-0">
        <span className={`${LABEL_SIZE} font-medium text-slate-500`}>{label}: </span>
        <span
          className={`
            ${FONT_SIZE}
            ${noWrap ? 'whitespace-nowrap' : 'break-words'}
            ${isEmpty ? 'text-slate-400 italic' : styles.value}
          `}>
          {isEmpty ? emptyText : value}
        </span>
      </div>
    </div>
  );
};

/* ===================== MAIN ===================== */

export default function TenderDataTable() {
  const [searchTerm, setSearchTerm] = useState('');
  const [filters, setFilters] = useState([]);
  const [sorts, setSorts] = useState([]);
  const [pagination, setPagination] = useState({
    currentPage: 1,
    rowsPerPage: 10
  });

  const params = useMemo(() => {
    const p = new URLSearchParams();
    p.append('response_type', 'datatable');

    if (searchTerm) p.append('search', searchTerm);
    if (filters.length) p.append('filters', JSON.stringify(filters));
    if (sorts.length) p.append('sort', JSON.stringify(sorts));

    p.append('page', pagination.currentPage);
    p.append('rows_per_page', pagination.rowsPerPage);
    return p;
  }, [searchTerm, filters, sorts, pagination]);

  const { data, isLoading, isError } = useGetAllTender(params.toString());

  const tenderList = data?.results || [];
  const totalItems = data?.count || 0;

  useEffect(() => {
    setPagination((p) => ({
      ...p,
      totalItems,
      totalPages: Math.ceil(totalItems / p.rowsPerPage)
    }));
  }, [totalItems]);

  const stageOrder = [
    'tender_checklist',
    'tender_technical',
    'customer_connection',
    'tender_supply_chain',
    'price_filling',
    'final_submission'
  ];

  return (
    <div className="max-w-full mx-auto mt-8 px-4 space-y-6">
      <ControlsPanel
        searchTerm={searchTerm}
        setSearchTerm={setSearchTerm}
        filters={filters}
        setFilters={setFilters}
        sortRules={sorts}
        setSortRules={setSorts}
      />

      <div className="rounded-xl border border-slate-200 bg-white shadow-sm overflow-hidden">
        {/* Header */}
        <div className="px-5 py-3 bg-indigo-600 text-white flex items-center gap-2">
          <ClipboardList className="w-5 h-5" />
          <span className="font-semibold text-sm">Tender Management</span>
        </div>

        {isLoading ? (
          <div className="p-6 text-center text-slate-500">Loading…</div>
        ) : isError ? (
          <div className="p-6 text-center text-red-500">Failed to load data</div>
        ) : !tenderList.length ? (
          <div className="h-60 flex items-center justify-center text-slate-500">
            No records found
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <Table className="table-fixed w-full min-w-[2600px]">
                <TableHeader>
                  <TableRow className="bg-slate-100 border-b-2 border-indigo-200">
                    {HEADERS.map((h) => (
                      <TableHead key={h.key} className={`${h.width}`}>
                        <span className="text-xs font-bold text-slate-700">{h.label}</span>
                      </TableHead>
                    ))}
                  </TableRow>
                </TableHeader>

                <TableBody>
                  {tenderList.map((tender) => {
                    const createdAt = new Date(tender.created_at);
                    const opening = tender.opening_date ? new Date(tender.opening_date) : null;
                    const closing = tender.closing_date ? new Date(tender.closing_date) : null;
                    const deadline = tender.deadline ? new Date(tender.deadline) : null;

                    return (
                      <TableRow key={tender.id} className="border-b hover:bg-slate-50">
                        <TableCell>
                          <Link
                            to={`${BASE_FRONTEND}/tender/tender-detail/${tender.tender_id}`}
                            className="text-xs text-indigo-600 font-bold">
                            {tender.tender_id}
                          </Link>
                          <div className="text-xs text-slate-500 break-all">
                            {tender.tender_number}
                          </div>
                        </TableCell>
                        {/* Tender Info */}
                        <TableCell>
                          <DataRow
                            icon={FileText}
                            label="Title"
                            value={tender.title}
                            variant="info"
                          />
                          <DataRow
                            icon={FileText}
                            label="Portal"
                            value={tender.source_portal}
                            noWrap
                          />
                          <DataRow icon={FileText} label="Description" value={tender.description} />
                        </TableCell>

                        {/* Status */}
                        <TableCell>
                          <StatusBadge status={tender.status} />
                        </TableCell>

                        {/* Dates */}
                        <TableCell>
                          <DataRow
                            icon={Clock}
                            label="Open"
                            value={opening?.toLocaleString() || '-'}
                            variant="success"
                            noWrap
                          />
                          <DataRow
                            icon={Clock}
                            label="Close"
                            value={closing?.toLocaleString() || '-'}
                            variant="danger"
                            noWrap
                          />
                          <DataRow
                            icon={Clock}
                            label="Deadline"
                            value={deadline?.toLocaleString() || '-'}
                            variant="warning"
                            noWrap
                          />
                        </TableCell>

                        {/* Location */}
                        <TableCell>
                          <DataRow icon={MapPin} label="Address" value={tender.address} />
                          <DataRow icon={MapPin} label="State" value={tender.state} />
                          <DataRow icon={MapPin} label="Pin" value={tender.pincode} noWrap />
                        </TableCell>

                        {/* Fees */}
                        <TableCell>
                          <DataRow
                            icon={IndianRupee}
                            label="EMD"
                            value={tender.emd_value}
                            variant="info"
                          />
                          <DataRow
                            icon={IndianRupee}
                            label="Tender"
                            value={tender.tender_value}
                            variant="info"
                          />
                        </TableCell>

                        {/* Stages */}
                        {stageOrder.map((stage) => {
                          const summary = extractStageSummary(
                            stage,
                            tender.form_metadata,
                            tender.stage_data
                          );
                          return (
                            <TableCell key={stage}>
                              <StageDataDialog
                                stageKey={stage}
                                sectionData={summary}
                                tender={tender}
                              />
                            </TableCell>
                          );
                        })}

                        {/* Created */}
                        <TableCell>
                          <DataRow
                            icon={Calendar}
                            label="Date"
                            value={createdAt.toLocaleDateString()}
                            noWrap
                          />
                          <DataRow
                            icon={Calendar}
                            label="Time"
                            value={createdAt.toLocaleTimeString([], {
                              hour: '2-digit',
                              minute: '2-digit'
                            })}
                            noWrap
                          />
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            </div>

            <TablePagination
              pagination={pagination}
              setPage={(page) => setPagination((p) => ({ ...p, currentPage: page }))}
            />
          </>
        )}
      </div>
    </div>
  );
}
