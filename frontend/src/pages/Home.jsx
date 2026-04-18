import { Link } from 'react-router-dom';
import { BASE_FRONTEND } from '@/utils/constants';

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';

import { ClipboardList, Table2, BarChart3, ListCheck } from 'lucide-react';

export default function Home() {
  const MODULE_CARDS = [
    {
      title: 'Tender List',
      icon: ListCheck,
      description:
        'Browse and manage all tenders in one unified workspace. Apply filters, search quickly, track status updates.',
      path: '/tender/tender-list',
      buttonText: 'Tender List',
      gradient: 'from-indigo-500 to-purple-600',
      buttonColor: 'bg-indigo-600 hover:bg-indigo-700'
    },
    {
      title: 'Logbook & Updates',
      icon: ClipboardList,
      description:
        'Update tender stage forms, upload documents, and maintain workflow activity via the logbook.',
      path: '/tender/logbook',
      buttonText: 'Open Logbook',
      gradient: 'from-blue-500 to-indigo-500',
      buttonColor: 'bg-blue-600 hover:bg-blue-700'
    },
    {
      title: 'Tender Data Table',
      icon: Table2,
      description:
        'View all tenders in a rich data table with stage summaries for analysis and visualisation.',
      path: '/tender/data-table',
      buttonText: 'View Data Table',
      gradient: 'from-emerald-500 to-teal-500',
      buttonColor: 'bg-emerald-600 hover:bg-emerald-700',
      buttonIcon: BarChart3
    }
  ];

  return (
    <div className="relative min-h-screen">
      {/* Background Blobs */}
      <div className="absolute inset-0 pointer-events-none">
        <div className="absolute top-[8%] left-1/2 -translate-x-1/2 w-[850px] h-[850px] bg-indigo-300/20 rounded-full blur-3xl" />
        <div className="absolute bottom-[5%] right-10 w-[400px] h-[400px] bg-purple-300/20 rounded-full blur-3xl" />
      </div>

      <div className="relative max-w-6xl mx-auto px-6 pt-20 pb-16">
        {/* HERO */}
        <div className="text-center mb-16">
          <h1 className="text-6xl font-extrabold tracking-tight text-zinc-900 drop-shadow-sm">
            <span className="bg-gradient-to-r from-indigo-600 to-purple-600 bg-clip-text text-transparent">
              NPI
            </span>
          </h1>

          <p className="mt-2 text-zinc-600 text-sm tracking-wide uppercase">
            New Product Initiative
          </p>

          <Badge className="mt-5 bg-indigo-600/90 text-white px-4 py-1.5 text-sm shadow">
            Project: TMS — Tender Management System
          </Badge>

          <p className="mt-4 text-zinc-600 max-w-xl mx-auto text-sm">
            A complete enterprise solution under NPI to manage tenders — create, update, track, and
            visualise all tender workflows efficiently.
          </p>
        </div>

        {/* MODULES */}
        <h2 className="text-2xl font-semibold text-zinc-800 mb-8">TMS Modules</h2>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
          {MODULE_CARDS.map((module, index) => {
            const Icon = module.icon;
            const ButtonIcon = module.buttonIcon;

            return (
              <Card
                key={index}
                className="hover:shadow-xl hover:-translate-y-1 transition-all duration-300 border border-gray-200 bg-white/80 backdrop-blur flex flex-col">
                <CardHeader
                  className={`p-5 bg-gradient-to-r ${module.gradient} rounded-t-lg text-white`}>
                  <CardTitle className="flex items-center gap-2 text-lg">
                    <Icon size={20} />
                    {module.title}
                  </CardTitle>
                </CardHeader>

                <CardContent className="p-5 pt-3 text-zinc-600 text-sm flex flex-col flex-1">
                  <p>{module.description}</p>

                  <div className="mt-auto pt-4">
                    <Link to={`${BASE_FRONTEND}${module.path}`}>
                      <Button
                        className={`w-full text-white flex items-center justify-center gap-2 ${module.buttonColor}`}>
                        {ButtonIcon && <ButtonIcon size={18} />}
                        {module.buttonText}
                      </Button>
                    </Link>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      </div>
    </div>
  );
}
