'use client';

import * as React from 'react';
import { ChevronDownIcon } from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Calendar } from '@/components/ui/calendar';
import { Popover, PopoverTrigger, PopoverContent } from '@/components/ui/popover';
import { cn } from '@/lib/utils';

export function DatePicker({
  date,
  onChange,
  placeholder = 'Select date',
  fromYear,
  toYear,
  disabled
}) {
  const [open, setOpen] = React.useState(false);
  const parsedDate = date instanceof Date ? date : date ? new Date(date) : null;
  const currentYear = new Date().getFullYear();
  const resolvedFromYear = fromYear ?? 1970;
  const resolvedToYear = toYear ?? currentYear + 2;

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button variant="outline" className="w-full justify-between font-normal">
          {parsedDate ? parsedDate.toLocaleDateString() : placeholder}
          <ChevronDownIcon className="h-4 w-4 opacity-60" />
        </Button>
      </PopoverTrigger>

      <PopoverContent className="w-auto overflow-hidden p-0" align="start">
        <Calendar
          mode="single"
          captionLayout="dropdown"
          fromYear={resolvedFromYear}
          toYear={resolvedToYear}
          defaultMonth={date}
          selected={date}
          onSelect={(d) => {
            onChange(d);
            setOpen(false);
          }}
          disabled={disabled}
          buttonVariant="ghost"
          classNames={{
            nav_button: 'h-8 w-8 rounded-md hover:bg-accent',
            nav_button_previous: 'absolute left-3 top-3',
            nav_button_next: 'absolute right-3 top-3',
            table: 'w-full border-collapse mt-2',
            head_row: 'grid grid-cols-7',
            head_cell: 'text-muted-foreground text-xs font-medium text-center py-1',
            row: 'grid grid-cols-7 mt-2',
            day: cn(
              'h-10 w-10 flex items-center justify-center rounded-md text-sm transition-all',
              'hover:bg-primary/10 hover:text-primary'
            ),
            day_selected: 'bg-primary text-white hover:bg-primary/90',
            day_range_start: 'bg-primary text-white rounded-l-md',
            day_range_end: 'bg-primary text-white rounded-r-md',
            day_range_middle: 'bg-primary/20 text-primary',
            day_today: 'border border-primary text-primary font-bold'
          }}
        />
      </PopoverContent>
    </Popover>
  );
}
