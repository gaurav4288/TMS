import { SidebarToggle } from '@/components/dashboard/SidebarToggle';

import { ChakrLogo } from '@/components/icon/AllDashboardIcons';
import { useSidebarToggle } from '@/hooks/useSidebarToggle';
import { useStore } from '@/hooks/useStore';
import { cn } from '@/lib/utils';
import { Menu } from './Menu';
import { Link } from 'react-router-dom';
import { BASE_FRONTEND } from '@/utils/constants';

export function Sidebar() {
  const sidebar = useStore(useSidebarToggle, (state) => state);
  if (!sidebar) return null;
  return (
    <aside
      className={cn(
        'fixed top-0 left-0 z-20 h-screen -translate-x-full lg:translate-x-0 transition-[width] ease-in-out duration-700',
        sidebar?.isOpen === false ? 'w-[90px]' : 'w-72'
      )}>
      <SidebarToggle isOpen={sidebar?.isOpen} setIsOpen={sidebar?.setIsOpen} />
      <div className="relative h-full flex flex-col px-3 py-4 overflow-y-auto shadow-md dark:shadow-zinc-800">
        <Link to={`${BASE_FRONTEND}/`} className="flex items-center gap-2">
          <ChakrLogo />
          <h1
            className={cn(
              'font-bold text-lg text-[#50AA72] whitespace-nowrap transition-[transform,opacity,display] ease-in-out duration-700',
              sidebar?.isOpen === false
                ? '-translate-x-96 opacity-0 hidden'
                : 'translate-x-0 opacity-100'
            )}>
            <p className="text-[28px] font-bold">Chakr</p>
            <p className="text-[28px] font-bold">Innovation</p>
          </h1>
        </Link>
        <Menu isOpen={sidebar?.isOpen} />
      </div>
    </aside>
  );
}
