'use client';

import { memo, useState, useMemo, useEffect } from 'react';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectItem,
  SelectContent
} from '@/components/ui/select';
import { Search, ArrowUpDown } from 'lucide-react';
import debounce from 'lodash/debounce';

function LogbookControls({ searchTerm, setSearchTerm, sortRule, setSortRule }) {
  const [inputValue, setInputValue] = useState(searchTerm || '');

  const debouncedUpdate = useMemo(
    () =>
      debounce((value) => {
        setSearchTerm(value);
      }, 400),
    []
  );

  useEffect(() => {
    return () => debouncedUpdate.cancel();
  }, []);

  const handleSearchChange = (e) => {
    const value = e.target.value;
    setInputValue(value);
    debouncedUpdate(value);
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
            onChange={handleSearchChange}
          />
        </div>

        <Select value={sortRule} onValueChange={(v) => setSortRule(v)}>
          <SelectTrigger className="w-[200px]">
            <ArrowUpDown className="w-4 h-4 mr-2" />
            <SelectValue placeholder="Sort By" />
          </SelectTrigger>

          <SelectContent>
            <SelectItem value="created_at_desc">Latest First</SelectItem>
            <SelectItem value="created_at_asc">Oldest First</SelectItem>
            <SelectItem value="title_asc">Title A → Z</SelectItem>
            <SelectItem value="title_desc">Title Z → A</SelectItem>
            <SelectItem value="deadline_asc">Deadline Soonest</SelectItem>
            <SelectItem value="deadline_desc">Deadline Latest</SelectItem>
          </SelectContent>
        </Select>
      </div>
    </div>
  );
}

export default memo(LogbookControls);
