import { NavToggle } from '@/components/icon/AllDashboardIcons';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';

export function SidebarToggle({ isOpen, setIsOpen }) {
    return (
        <div
            className={`invisible lg:visible absolute top-[12px] transition-transform duration-700  ${
                isOpen ? 'right-[10px]' : '-right-[40px]'
            } z-20`}>
            <Button
                onClick={() => setIsOpen?.()}
                className="rounded-md w-8 h-8"
                variant="ghost"
                size="icon">
                <NavToggle
                    className={cn(
                        'transition-transform ease-in-out duration-700',
                        isOpen === false ? 'rotate-180' : 'rotate-0'
                    )}
                />
            </Button>
        </div>
    );
}
