'use client';

import { useMemo, useState } from 'react';
import { Drawer, DrawerContent, DrawerHeader, DrawerTitle } from '@/components/ui/drawer';

import { Button } from '@/components/ui/button';
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem
} from '@/components/ui/select';
import { SORT_FIELDS_DT, SORT_FIELDS_AT } from '@/utils/constants';

import { ArrowUpWideNarrow, ArrowDownWideNarrow, Trash2, Plus } from 'lucide-react';

export default function SortPanel({ open, setOpen, sorts, setSorts, type = 'DT' }) {
  const [rows, setRows] = useState(sorts);

  const SORT_FIELDS = useMemo(() => (type === 'DT' ? SORT_FIELDS_DT : SORT_FIELDS_AT), [type]);

  const addRow = () => {
    setRows([...rows, { field: '', direction: '' }]);
  };

  const removeRow = (field) => {
    setRows(rows.filter((r) => r.field !== field));
  };

  const updateRow = (field, patch) => {
    setRows(rows.map((r) => (r.field === field ? { ...r, ...patch } : r)));
  };

  const applySorts = () => {
    const final = rows.filter((r) => r.field && r.direction);
    setSorts(final);
    setOpen(false);
  };

  return (
    <Drawer open={open} onOpenChange={setOpen}>
      <DrawerContent className="p-4 max-w-lg mx-auto">
        <DrawerHeader>
          <DrawerTitle>Advanced Sorting</DrawerTitle>
        </DrawerHeader>

        <div className="space-y-6">
          {rows.map((row) => (
            <div
              key={row.field || Math.random()}
              className="grid grid-cols-1 md:grid-cols-3 gap-3 p-3 border rounded-lg bg-gray-50">
              <Select value={row.field} onValueChange={(v) => updateRow(row.field, { field: v })}>
                <SelectTrigger>
                  <SelectValue placeholder="Field" />
                </SelectTrigger>

                <SelectContent>
                  {SORT_FIELDS.map((f) => (
                    <SelectItem key={f.id} value={f.id}>
                      {f.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>

              <Select
                value={row.direction}
                onValueChange={(v) => updateRow(row.field, { direction: v })}
                disabled={!row.field}>
                <SelectTrigger>
                  <SelectValue placeholder="Direction" />
                </SelectTrigger>

                <SelectContent>
                  <SelectItem value="asc">
                    Ascending <ArrowUpWideNarrow className="inline ml-2 w-4 h-4" />
                  </SelectItem>

                  <SelectItem value="desc">
                    Descending <ArrowDownWideNarrow className="inline ml-2 w-4 h-4" />
                  </SelectItem>
                </SelectContent>
              </Select>

              <div className="flex items-center justify-center">
                <Trash2
                  className="text-red-500 cursor-pointer"
                  onClick={() => removeRow(row.field)}
                />
              </div>
            </div>
          ))}

          <Button variant="outline" className="flex items-center gap-2" onClick={addRow}>
            <Plus size={16} /> Add More Sorting
          </Button>

          <Button className="w-full" onClick={applySorts}>
            Apply Sorting
          </Button>
        </div>
      </DrawerContent>
    </Drawer>
  );
}
