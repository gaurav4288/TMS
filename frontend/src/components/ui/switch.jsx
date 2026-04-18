import * as React from 'react';
import * as SwitchPrimitives from '@radix-ui/react-switch';

import { cn } from '@/lib/utils';

const switchVariants = {
  default: {
    track: '',
    thumb: ''
  },
  purple: {
    track: 'data-[state=checked]:bg-white data-[state=unchecked]:bg-purple-300/60',
    thumb:
      'bg-purple-200 data-[state=checked]:bg-indigo-600 data-[state=checked]:shadow-[0_0_6px_rgba(255,255,255,0.9)]'
  },
  white: {
    track: 'data-[state=checked]:bg-white data-[state=unchecked]:bg-indigo-200',
    thumb: 'bg-indigo-500 data-[state=checked]:bg-indigo-600'
  },
  neon: {
    track: 'data-[state=checked]:bg-green-500 data-[state=unchecked]:bg-gray-300/50',
    thumb:
      'bg-gray-100 data-[state=checked]:bg-white data-[state=checked]:shadow-[0_0_8px_rgba(34,197,94,1)]'
  }
};

const Switch = React.forwardRef(({ className, variant = 'default', ...props }, ref) => {
  const selected = switchVariants[variant] || switchVariants.default;

  return (
    <SwitchPrimitives.Root
      ref={ref}
      className={cn(
        'peer inline-flex h-5 w-9 shrink-0 cursor-pointer items-center rounded-full border-2 border-transparent shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background disabled:cursor-not-allowed disabled:opacity-50',
        selected.track,
        className
      )}
      {...props}>
      <SwitchPrimitives.Thumb
        className={cn(
          'pointer-events-none block h-4 w-4 rounded-full shadow-lg ring-0 transition-transform data-[state=checked]:translate-x-4 data-[state=unchecked]:translate-x-0',
          selected.thumb
        )}
      />
    </SwitchPrimitives.Root>
  );
});

Switch.displayName = SwitchPrimitives.Root.displayName;

export { Switch };
