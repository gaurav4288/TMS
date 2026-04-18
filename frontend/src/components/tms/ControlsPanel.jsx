'use client';

import { useState, memo, useEffect, useMemo } from 'react';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectItem,
  SelectContent
} from '@/components/ui/select';

import { Search, Filter, ArrowUpDown, X, Plus } from 'lucide-react';

import FilterPanel from './FilterPanel';
import SortPanel from './SortPanel';
import { TENDER_STATUS_DT, TENDER_STATUS_AT } from '@/utils/constants';
import { snakeToPascalCase } from '@/utils/utils';
import { debounce } from 'lodash';

function ControlsPanel({
  searchTerm,
  setSearchTerm,
  filters,
  setFilters,
  sortRules,
  setSortRules,
  type = 'DT'
}) {
  const [openFilterPanel, setOpenFilterPanel] = useState(false);
  const [openSortPanel, setOpenSortPanel] = useState(false);

  const statusFilter = filters.find((f) => f.field === 'status');
  const statusValue = statusFilter ? statusFilter.value : 'all';
  const [inputValue, setInputValue] = useState(searchTerm);

  const debouncedUpdate = useMemo(
    () =>
      debounce((value) => {
        setSearchTerm(value);
      }, 400),
    []
  );

  const STATUS_OPTIONS = useMemo(() => {
    const source = type === 'DT' ? TENDER_STATUS_DT : TENDER_STATUS_AT;

    return source.map((s) => ({
      label: snakeToPascalCase(s),
      value: s
    }));
  }, [type]);

  useEffect(() => {
    return () => debouncedUpdate.cancel();
  }, []);

  const handleSearchInput = (e) => {
    const value = e.target.value;
    setInputValue(value);
    debouncedUpdate(value);
  };

  const handleStatusChange = (value) => {
    if (value === 'all') {
      setFilters((prev) => prev.filter((f) => f.field !== 'status'));
      return;
    }

    setFilters((prev) => [
      ...prev.filter((f) => f.field !== 'status'),
      {
        field: 'status',
        type: 'value',
        value
      }
    ]);
  };

  const removeFilter = (field) => {
    setFilters((prev) => prev.filter((f) => f.field !== field));
  };

  const removeSort = (field) => {
    setSortRules((prev) => prev.filter((s) => s.field !== field));
  };

  return (
    <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm space-y-4">
      <div className="flex flex-col md:flex-row gap-3 items-center">
        <div className="relative flex-1 w-full">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 w-4 h-4" />
          <Input
            placeholder="Search tenders..."
            className="pl-10"
            value={inputValue}
            onChange={handleSearchInput}
          />
        </div>

        <Select value={statusValue} onValueChange={handleStatusChange}>
          <SelectTrigger className="w-[180px]">
            <Filter size={16} className="mr-2" />
            <SelectValue placeholder="Status" />
          </SelectTrigger>

          <SelectContent>
            <SelectItem value="all">All Status</SelectItem>
            {STATUS_OPTIONS.map((st) => (
              <SelectItem key={st.value} value={st.value}>
                {st.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Button
          variant="outline"
          className="flex gap-2 items-center"
          onClick={() => setOpenFilterPanel(true)}>
          <Plus size={16} />
          Add Filter
        </Button>

        <Button
          variant="outline"
          className="flex gap-2 items-center"
          onClick={() => setOpenSortPanel(true)}>
          <ArrowUpDown size={16} />
          Sorting
        </Button>
      </div>

      {filters.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {filters.map((f) => (
            <button
              key={f.field}
              className="px-3 py-1 text-xs bg-indigo-100 text-indigo-700 rounded-full flex items-center gap-2 cursor-pointer"
              onClick={() => setOpenFilterPanel(true)}>
              {f.field.replace('_', ' ').toUpperCase()}:{' '}
              {f.type === 'value' ? f.value : `${f.start} → ${f.end}`}
              <X
                size={14}
                onClick={(e) => {
                  e.stopPropagation();
                  removeFilter(f.field);
                }}
              />
            </button>
          ))}
        </div>
      )}

      {/* ACTIVE SORT TAGS */}
      {sortRules.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {sortRules.map((s) => (
            <span
              key={s.field}
              className="px-3 py-1 text-xs bg-orange-100 text-orange-700 rounded-full flex items-center gap-2 cursor-pointer"
              onClick={() => setOpenSortPanel(true)}>
              {s.field} ({s.direction})
              <X
                size={14}
                onClick={(e) => {
                  e.stopPropagation();
                  removeSort(s.field);
                }}
              />
            </span>
          ))}
        </div>
      )}

      <FilterPanel
        open={openFilterPanel}
        setOpen={setOpenFilterPanel}
        filters={filters}
        setFilters={setFilters}
        type={type}
      />

      <SortPanel
        open={openSortPanel}
        setOpen={setOpenSortPanel}
        sorts={sortRules}
        setSorts={setSortRules}
        type={type}
      />
    </div>
  );
}

export default memo(ControlsPanel);
