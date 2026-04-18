import { useTheme } from 'next-themes';
import { Toaster as Sonner } from 'sonner';

export function Toaster(props) {
  const { theme = 'system' } = useTheme();

  return (
    <Sonner
      theme={theme}
      position="top-right"
      expand={true}
      richColors
      closeButton
      duration={4000}
      className="toaster group"
      toastOptions={{
        classNames: {
          toast: `
            group toast
            group-[.toaster]:backdrop-blur-md
            group-[.toaster]:bg-white/80
            dark:group-[.toaster]:bg-neutral-900/80
            group-[.toaster]:border
            group-[.toaster]:border-border
            group-[.toaster]:shadow-lg
            group-[.toaster]:rounded-xl
            group-[.toaster]:p-4
            group-[.toaster]:flex
            group-[.toaster]:items-start
            group-[.toaster]:gap-3
            transition-all duration-300 ease-in-out
            hover:scale-[1.02] hover:shadow-xl
          `,
          title: `
            font-semibold text-sm tracking-tight
            group-[.toast]:text-foreground
            dark:group-[.toast]:text-zinc-100
          `,
          description: `
            text-sm leading-snug
            group-[.toast]:text-muted-foreground
            dark:group-[.toast]:text-zinc-400
          `,
          actionButton: `
            group-[.toast]:bg-primary
            group-[.toast]:text-primary-foreground
            group-[.toast]:rounded-md
            group-[.toast]:px-3 group-[.toast]:py-1
            hover:opacity-90 transition
          `,
          cancelButton: `
            group-[.toast]:bg-muted
            group-[.toast]:text-muted-foreground
            group-[.toast]:rounded-md
            group-[.toast]:px-3 group-[.toast]:py-1
            hover:bg-zinc-100 dark:hover:bg-zinc-800 transition
          `
        }
      }}
      {...props}
    />
  );
}
