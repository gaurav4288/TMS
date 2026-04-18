export function Footer() {
  return (
    <footer className="w-full bg-white dark:bg-zinc-900 border-t border-zinc-200 dark:border-zinc-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-8 py-4">
        <p className="text-xs sm:text-sm text-zinc-500 dark:text-zinc-400">
          © {new Date().getFullYear()} New Product Initiative(NPI) — All rights reserved.
        </p>
      </div>
    </footer>
  );
}
