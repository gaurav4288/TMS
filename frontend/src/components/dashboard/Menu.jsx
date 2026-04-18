import { Link, useLocation } from 'react-router-dom';

import { CollapseMenuButton } from '@/components/dashboard/CollapseMenuButton';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Tooltip, TooltipTrigger, TooltipContent, TooltipProvider } from '@/components/ui/tooltip';
import { cn } from '@/lib/utils';
import { useFilteredMenu } from '@/hooks/useFilteredMenu';

export function Menu({ isOpen }) {
  const location = useLocation();
  const pathname = location.pathname;
  const { filteredMenu, isLoading } = useFilteredMenu(pathname);
  if (isLoading) return null;

  return (
    <ScrollArea className="[&>div>div[style]]:!block">
      <nav className="mt-8 h-full w-full">
        <ul
          className={cn(
            'flex flex-col items-start space-y-1 px-2',
            'min-h-[calc(100vh-48px-36px-16px-32px)]',
            'lg:min-h-[calc(100vh-32px-40px-32px)]'
          )}>
          {filteredMenu.map(({ groupLabel, menus }, groupIndex) => (
            <li key={groupIndex} className={cn('w-full', groupLabel ? 'pt-5' : '')}>
              {/* --- Group Label --- */}
              {groupLabel ? (
                isOpen ? (
                  <p className="text-sm font-medium text-muted-foreground px-4 pb-2 max-w-[248px] truncate">
                    {groupLabel}
                  </p>
                ) : (
                  <TooltipProvider>
                    <Tooltip delayDuration={100}>
                      <TooltipTrigger asChild>
                        <div className="flex justify-center items-center w-full py-1">
                          <span className="text-muted-foreground text-sm">...</span>
                        </div>
                      </TooltipTrigger>
                      <TooltipContent side="right">
                        <p>{groupLabel}</p>
                      </TooltipContent>
                    </Tooltip>
                  </TooltipProvider>
                )
              ) : (
                <p className="pb-2" />
              )}

              {/* --- Menu Items --- */}
              {menus.map(({ href, label, icon: Icon, active, submenus }, menuIndex) => (
                <div className="w-full" key={`${groupIndex}-${menuIndex}`}>
                  {submenus.length === 0 ? (
                    <TooltipProvider disableHoverableContent>
                      <Tooltip delayDuration={100}>
                        <TooltipTrigger asChild>
                          <Button
                            variant={active ? 'sideNav' : 'sideNavHover'}
                            className="w-full justify-start h-10 mb-1"
                            asChild>
                            <Link to={href}>
                              {/* Icon */}
                              <span
                                className={cn(
                                  'transition-all duration-200',
                                  isOpen ? 'mr-4' : 'mr-0'
                                )}>
                                <Icon size={18} />
                              </span>

                              {/* Label */}
                              <p
                                className={cn(
                                  'max-w-[200px] truncate transition-all duration-200',
                                  isOpen ? 'translate-x-0 opacity-100' : '-translate-x-96 opacity-0'
                                )}>
                                {label}
                              </p>
                            </Link>
                          </Button>
                        </TooltipTrigger>

                        {!isOpen && (
                          <TooltipContent side="right">
                            <p>{label}</p>
                          </TooltipContent>
                        )}
                      </Tooltip>
                    </TooltipProvider>
                  ) : (
                    <CollapseMenuButton
                      icon={Icon}
                      label={label}
                      active={active}
                      submenus={submenus}
                      isOpen={isOpen}
                    />
                  )}
                </div>
              ))}
            </li>
          ))}
        </ul>
      </nav>
    </ScrollArea>
  );
}
