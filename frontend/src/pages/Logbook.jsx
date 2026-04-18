'use client';

import { useState, useEffect, useMemo } from 'react';
import { Link } from 'react-router-dom';

import { BASE_FRONTEND } from '@/utils/constants';
import { useGetAllTender } from '@/hooks/useTender';

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow
} from '@/components/ui/table';
import { ClipboardList, FileText, PenLine } from 'lucide-react';

import { TablePagination } from '@/components/tms/TablePagination';
import LogbookControls from '@/components/tms/LogbookControls';
import { StatusBadge } from '@/components/tms/StatusBadge';

const ICON = 'w-3.5 h-3.5 flex-shrink-0';
const FONT_SIZE = 'text-xs';
const LABEL_SIZE = 'text-xs';

const VARIANTS = {
  default: { icon: 'text-slate-500', value: 'text-slate-700' },
  success: { icon: 'text-green-600', value: 'text-green-700 font-semibold' },
  danger: { icon: 'text-red-600', value: 'text-red-700 font-semibold' },
  warning: { icon: 'text-orange-600', value: 'text-orange-600 font-bold' },
  info: { icon: 'text-indigo-600', value: 'text-indigo-700 font-semibold' }
};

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

  const styles = VARIANTS[variant] || VARIANTS.default;

  return (
    <div className="flex items-start gap-2 py-1">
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

export default function Logbook() {
  const [searchTerm, setSearchTerm] = useState('');
  const [sortRule, setSortRule] = useState('created_at_desc');
  const [pagination, setPagination] = useState({
    currentPage: 1,
    rowsPerPage: 10,
    totalPages: 1,
    totalItems: 0
  });

  const queryString = useMemo(() => {
    const p = new URLSearchParams();
    p.append('response_type', 'logbook');
    if (searchTerm) p.append('search', searchTerm);

    if (sortRule) {
      const [field, direction] = sortRule.split('_');
      p.append('sort', JSON.stringify([{ field, direction }]));
    }

    p.append('page', pagination.currentPage);
    p.append('rows_per_page', pagination.rowsPerPage);

    return p.toString();
  }, [searchTerm, sortRule, pagination.currentPage, pagination.rowsPerPage]);

  const { data, isLoading, isError } = useGetAllTender(queryString);

  const tenderList = data?.results || [];
  const totalItems = data?.count || 0;
  const totalPages = Math.ceil(totalItems / pagination.rowsPerPage);

  useEffect(() => {
    setPagination((prev) => ({
      ...prev,
      totalItems,
      totalPages
    }));
  }, [totalItems, totalPages]);

  const handlePageChange = (page) => {
    setPagination((p) => ({
      ...p,
      currentPage: page
    }));
  };

  /* --------------------------------------------------
     RENDER
  -------------------------------------------------- */
  return (
    <div className="max-w-6xl mx-auto mt-8 px-4 space-y-6">
      <div className="rounded-xl border border-gray-200 bg-white shadow-sm overflow-hidden">
        <div className="px-5 py-3 bg-gradient-to-r from-indigo-500 to-purple-600 flex items-center gap-2 text-white">
          <ClipboardList size={20} />
          <span className="font-medium">Daily Work Log</span>
        </div>

        <LogbookControls
          searchTerm={searchTerm}
          setSearchTerm={setSearchTerm}
          sortRule={sortRule}
          setSortRule={setSortRule}
        />

        {isLoading && <div className="p-5 text-center text-gray-600">Loading logbook...</div>}
        {isError && <div className="p-5 text-center text-red-500">Failed to load records.</div>}

        {!isLoading && !isError && !tenderList.length && (
          <div className="flex items-center justify-center h-60">
            <p className="text-zinc-500 text-lg font-medium">No log entries available.</p>
          </div>
        )}

        {!isLoading && !isError && tenderList.length > 0 && (
          <>
            <Table>
              <TableHeader>
                <TableRow className="bg-gray-50/80 border-b">
                  <TableHead>Tender ID</TableHead>
                  <TableHead>Basic Information</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Deadline</TableHead>
                  <TableHead className="text-center">Action</TableHead>
                </TableRow>
              </TableHeader>

              <TableBody>
                {tenderList.map((tender) => (
                  <TableRow key={tender.id} className="hover:bg-gray-50 transition-colors">
                    {/* TENDER TITLE */}
                    <TableCell>
                      <Link
                        to={`${BASE_FRONTEND}/tender/tender-detail/${tender.tender_id}`}
                        className="text-xs text-indigo-600 font-bold">
                        {tender.tender_id}
                      </Link>
                      <div className="text-xs text-slate-500 break-all">{tender.tender_number}</div>
                    </TableCell>
                    {/* Tender Info */}
                    <TableCell>
                      <DataRow icon={FileText} label="Title" value={tender.title} variant="info" />
                      <DataRow icon={FileText} label="Portal" value={tender.source_portal} noWrap />
                      <DataRow icon={FileText} label="Description" value={tender.description} />
                    </TableCell>

                    {/* PROGRESS */}
                    <TableCell>
                      <StatusBadge status={tender.status} />
                    </TableCell>

                    {/* DEADLINE */}
                    <TableCell>
                      {tender.deadline ? (
                        <span className="text-red-600 font-medium">
                          {new Date(tender.deadline).toLocaleDateString()}
                        </span>
                      ) : (
                        '-'
                      )}
                    </TableCell>

                    {/* ACTION */}
                    <TableCell className="text-center">
                      <Link
                        to={`${BASE_FRONTEND}/tender/tender-fill/${tender.tender_id}`}
                        className="inline-flex items-center gap-2 bg-indigo-600 hover:bg-indigo-700 text-white px-3 py-1.5 rounded-md shadow-sm">
                        <PenLine size={15} />
                        Update Now
                      </Link>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>

            <TablePagination pagination={pagination} setPage={handlePageChange} />
          </>
        )}
      </div>
    </div>
  );
}
