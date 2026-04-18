import { getMenuList } from '@/lib/menu-list';
import { useCheckPermission } from '@/hooks/useAuth';

export function useFilteredMenu(pathname) {
  const menuList = getMenuList(pathname);

  // Extract all permission keys
  const permissions = menuList
    .flatMap((group) =>
      group.menus.flatMap((menu) => [
        menu.permission,
        ...(menu.submenus?.map((sub) => sub.permission) || [])
      ])
    )
    .filter(Boolean);

  const { data: permissionMap = {}, isLoading } = useCheckPermission(
    permissions.length ? permissions : null,
    'detailed'
  );

  const filteredMenu = menuList.map((group) => ({
    ...group,

    menus: group.menus
      .filter((menu) => {
        if (!menu.permission) return true;

        return permissionMap?.[menu.permission];
      })
      .map((menu) => ({
        ...menu,

        submenus: (menu.submenus || []).filter((sub) => {
          if (!sub.permission) return true;

          return permissionMap?.[sub.permission];
        })
      }))
  }));

  return {
    filteredMenu,
    isLoading
  };
}
