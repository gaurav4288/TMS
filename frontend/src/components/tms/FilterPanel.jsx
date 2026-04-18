'use client';

import { useState, useEffect, useMemo } from 'react';
import { Drawer, DrawerContent, DrawerHeader, DrawerTitle } from '@/components/ui/drawer';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem
} from '@/components/ui/select';

import { Trash2, Plus } from 'lucide-react';

import { DatePicker } from '../ui/date-picker';
import { FILTER_FIELDS_DT, FILTER_FIELDS_AT } from '@/utils/constants';

export default function FilterPanel({ open, setOpen, filters, setFilters, type = 'DT' }) {
  const [rows, setRows] = useState([]);

  const FILTER_FIELDS = useMemo(
    () => (type === 'DT' ? FILTER_FIELDS_DT : FILTER_FIELDS_AT),
    [type]
  );

  useEffect(() => {
    if (!open) return;

    if (filters.length) {
      setRows(
        filters.map((f) => ({
          field: f.field,
          value: f.value || '',
          from: f.start ? new Date(f.start) : null,
          to: f.end ? new Date(f.end) : null
        }))
      );
    } else {
      setRows([{ field: '', value: '', from: null, to: null }]);
    }
  }, [open]);

  const addRow = () => {
    setRows([...rows, { field: '', value: '', from: null, to: null }]);
  };

  const removeRow = (field) => {
    setRows(rows.filter((r) => r.field !== field));
  };

  const updateRow = (field, patch) => {
    setRows(rows.map((r) => (r.field === field ? { ...r, ...patch } : r)));
  };

  const applyFilters = () => {
    const final = rows
      .filter((r) => r.field)
      .map((r) => {
        const meta = FILTER_FIELDS.find((f) => f.id === r.field);

        if (meta.type === 'date') {
          return {
            field: r.field,
            type: 'date_range',
            start: r.from ? r.from.toISOString() : null,
            end: r.to ? r.to.toISOString() : null
          };
        }

        return {
          field: r.field,
          type: 'value',
          value: r.value
        };
      });

    setFilters(final);
    setOpen(false);
  };

  return (
    <Drawer open={open} onOpenChange={setOpen}>
      <DrawerContent className="p-4 max-w-2xl mx-auto">
        <DrawerHeader>
          <DrawerTitle>Advanced Filters</DrawerTitle>
        </DrawerHeader>

        <div className="space-y-6">
          {rows.map((row, idx) => {
            const meta = FILTER_FIELDS.find((f) => f.id === row.field);

            return (
              <div
                key={idx}
                className="grid grid-cols-1 md:grid-cols-4 gap-3 p-3 border rounded-lg bg-gray-50">
                <Select
                  value={row.field}
                  onValueChange={(v) =>
                    updateRow(row.field, {
                      field: v,
                      value: '',
                      from: null,
                      to: null
                    })
                  }>
                  <SelectTrigger>
                    <SelectValue placeholder="Field" />
                  </SelectTrigger>
                  <SelectContent>
                    {FILTER_FIELDS.map((f) => (
                      <SelectItem key={f.id} value={f.id}>
                        {f.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>

                <div className="col-span-2">
                  {meta?.type === 'string' && (
                    <Input
                      placeholder="Value..."
                      value={row.value}
                      onChange={(e) => updateRow(row.field, { value: e.target.value })}
                    />
                  )}

                  {meta?.type === 'choice' && (
                    <Select
                      value={row.value}
                      onValueChange={(v) => updateRow(row.field, { value: v })}>
                      <SelectTrigger>
                        <SelectValue placeholder="Select" />
                      </SelectTrigger>
                      <SelectContent>
                        {meta.choices.map((c) => (
                          <SelectItem key={c.value} value={c.value}>
                            {c.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  )}

                  {meta?.type === 'date' && (
                    <div className="flex gap-3">
                      <DatePicker
                        date={row.from}
                        onChange={(d) => updateRow(row.field, { from: d })}
                        placeholder="From"
                      />

                      <DatePicker
                        date={row.to}
                        onChange={(d) => updateRow(row.field, { to: d })}
                        placeholder="To"
                      />
                    </div>
                  )}
                </div>

                <div className="flex items-center justify-center">
                  <Trash2
                    className="text-red-500 cursor-pointer"
                    onClick={() => removeRow(row.field)}
                  />
                </div>
              </div>
            );
          })}

          <Button variant="outline" className="flex items-center gap-2" onClick={addRow}>
            <Plus size={16} />
            Add Another Filter
          </Button>

          <Button className="w-full mt-4" onClick={applyFilters}>
            Apply Filters
          </Button>
        </div>
      </DrawerContent>
    </Drawer>
  );
}
