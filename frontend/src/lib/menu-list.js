// src/lib/getMenuList.js

import {
  BotIcon,
  DailyTestReportIcon,
  DashboardIcon,
  DataFormsIcon,
  DataTableIcon,
  GraphGenIcon,
  LogbookIcon,
  PickSlotIcon
} from '@/components/icon/AllDashboardIcons';
import { BASE_FRONTEND } from '@/utils/constants';

export const getMenuList = (pathname) => [
  {
    groupLabel: '',
    menus: [
      {
        href: `${BASE_FRONTEND}/`,
        label: 'Home',
        active: pathname === `${BASE_FRONTEND}/` || pathname === `${BASE_FRONTEND}`,
        icon: DashboardIcon,
        submenus: []
        // permission: 'create_tender_page'
      },
      {
        href: `${BASE_FRONTEND}/tender`,
        label: 'Tender',
        icon: DataTableIcon,
        submenus: [
          {
            href: `${BASE_FRONTEND}/tender/tender-list`,
            label: 'Tender List',
            active: pathname === `${BASE_FRONTEND}/tender/tender-list`
          },
          {
            href: `${BASE_FRONTEND}/tender/logbook`,
            label: 'Logbook',
            active: pathname === `${BASE_FRONTEND}/tender/logbook`
          },
          {
            href: `${BASE_FRONTEND}/tender/data-table`,
            label: 'Data Table',
            active: pathname === `${BASE_FRONTEND}/tender/data-table`
          }
        ]
      }
    ]
  }
];
