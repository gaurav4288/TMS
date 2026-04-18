import { Sidebar } from '@/components/dashboard/Sidebar';
import { Navbar } from '@/components/dashboard/Navbar';
import { Footer } from '@/components/dashboard/Footer';
import { useSidebarToggle } from '@/hooks/useSidebarToggle';
import { useStore } from '@/hooks/useStore';
import { cn } from '@/lib/utils';
import { HeroBreadCrumb } from '@/components/dashboard/HeroBreadCrumb';
import { useCheckPermission } from '@/hooks/useAuth';

export default function AdminPanelLayout({
  title,
  description,
  breadcrumb = [],
  children,
  permission = null
}) {
  const sidebar = useStore(useSidebarToggle, (state) => state);
  const { data, isLoading } = useCheckPermission(permission);

  if (!sidebar) return null;

  if (permission && isLoading) {
    return <div className="p-10">Checking access...</div>;
  }

  return (
    <div className="w-full min-h-screen bg-gradient-to-br from-zinc-50 to-zinc-100 dark:from-zinc-900 dark:to-zinc-950">
      <Sidebar />

      <main
        className={cn(
          'transition-all ease-in-out duration-500 relative',
          'min-h-screen',
          sidebar?.isOpen === false ? 'lg:ml-[90px]' : 'lg:ml-72'
        )}>
        <Navbar />

        {permission && data && !data.allowed ? (
          <div className="flex items-center justify-center min-h-screen">
            <h2 className="text-xl font-semibold">
              You do not have permission to access this page.
            </h2>
          </div>
        ) : (
          <div className="max-w-7xl mx-auto px-4 sm:px-8 py-8">
            {breadcrumb && breadcrumb.length > 0 && (
              <div className="mb-4">
                <HeroBreadCrumb option={breadcrumb} />
              </div>
            )}

            {title && (
              <div className="mb-6">
                <h1 className="text-3xl font-bold tracking-tight text-zinc-800 dark:text-zinc-100">
                  {title}
                </h1>

                {description && (
                  <p className="text-sm text-zinc-600 dark:text-zinc-300 mt-1">{description}</p>
                )}

                <div className="mt-2 h-[2px] w-12 bg-gradient-to-r from-indigo-500 to-purple-600 rounded-full"></div>
              </div>
            )}

            <div className="animate-fadeIn">{children}</div>
          </div>
        )}
      </main>

      <footer
        className={cn(
          'transition-all ease-in-out duration-500 mt-10',
          sidebar?.isOpen === false ? 'lg:ml-[90px]' : 'lg:ml-72'
        )}>
        <Footer />
      </footer>
    </div>
  );
}
