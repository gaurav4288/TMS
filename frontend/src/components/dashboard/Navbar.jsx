import { UserNav } from '@/components/dashboard/UserNav';
import NotificationBellDropdown from './NotificationBellDropdown';

export function Navbar() {
  return (
    <header className="sticky top-0 z-10 w-full bg-background/95 shadow backdrop-blur supports-[backdrop-filter]:bg-background/60 ">
      <div className="mx-4 sm:mx-8 flex h-14 items-center">
        <div className="flex items-center space-x-4 lg:space-x-0">
          <h1 className="pl-5 text-[#2C2C2C]/60 text- font-semibold">NPI</h1>
        </div>

        <div className="flex flex-1 items-center space-x-2 justify-end">
          <NotificationBellDropdown />
          <UserNav />
        </div>
      </div>
    </header>
  );
}
