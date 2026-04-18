import { Route, Routes } from 'react-router-dom';

import Error404 from './pages/Error404';

import './App.css';

import Home from './pages/Home';
import CreateTender from './components/tms/CreateTender';
import TenderFill from './pages/TenderFill';
import Profile from './pages/Profile';
import AdminPanelLayout from './components/dashboard/AdminPanelLayout';
import { MetaTag } from './components/dashboard/MetaTag';
import Logbook from './pages/Logbook';
import TenderDataTable from './pages/TenderDataTable';
import { BASE_FRONTEND } from '@/utils/constants';
import TenderList from './pages/TenderList';
import TenderDetail from './pages/TenderDetail';
import TenderMindmap from './pages/TenderMindmap';
import CreateTenderPage from './pages/CreateTenderPage';
import { useGlobalTenderSSE } from '@/hooks/useGlobalTenderSSE';
import TenderProcessingFloatingCard from './components/common/TenderProcessingFloatingCard';

const App = () => {
  const APP_ROUTES = [
    {
      navbar: 'tender',
      path: '',
      element: <Home />,
      metaTitle: 'Home'
    },
    {
      navbar: 'tender',
      path: 'profile',
      element: <Profile />,
      metaTitle: 'Profile'
    },
    {
      navbar: 'tender',
      path: 'tender/create-tender',
      element: <CreateTenderPage />,
      metaTitle: 'Create Tender',
      permission: 'create_tender_page',
      description: 'Fill in the tender details to create a new tender.',
      breadcrumb: [
        { text: 'Home', route: `${BASE_FRONTEND}` },
        { text: 'TMS' },
        { text: 'Logbook', route: `${BASE_FRONTEND}/tender/logbook` },
        { text: 'Create Tender', active: true }
      ]
    },
    {
      navbar: 'tender',
      path: 'tender/tender-fill/:id',
      element: <TenderFill />,
      metaTitle: 'Tender Fill',
      description: 'View and manage all tenders .',
      breadcrumb: [
        { text: 'Home', route: `${BASE_FRONTEND}` },
        { text: 'TMS' },
        { text: 'Logbook', route: `${BASE_FRONTEND}/tender/logbook` },
        { text: 'Tender Filling', active: true }
      ]
    },
    {
      navbar: 'tender',
      path: 'tender/logbook',
      element: <Logbook />,
      metaTitle: 'Tender Logbook',
      description: 'Update forms, track progress, upload documents & manage tender workflow',
      breadcrumb: [
        { text: 'Home', route: `${BASE_FRONTEND}` },
        { text: 'TMS' },
        { text: 'Logbook', active: true }
      ]
    },
    {
      navbar: 'tender',
      path: 'tender/data-table',
      element: <TenderDataTable />,
      metaTitle: 'Tender Data Table',
      description: 'View all tenders & stage summaries with detailed information',
      breadcrumb: [
        { text: 'Home', route: `${BASE_FRONTEND}` },
        { text: 'TMS' },
        { text: 'Data Table', active: true }
      ]
    },
    {
      navbar: 'tender',
      path: 'tender/tender-list',
      element: <TenderList />,
      metaTitle: 'Tender List',
      description: 'All tenders overview with actions',
      breadcrumb: [
        { text: 'Home', route: `${BASE_FRONTEND}` },
        { text: 'TMS' },
        { text: 'Tender List', active: true }
      ]
    },
    {
      navbar: 'tender',
      path: 'tender/tender-detail/:id',
      element: <TenderDetail />,
      metaTitle: 'Tender Detail',
      description: 'View all tenders with detailed information.',
      breadcrumb: [
        { text: 'Home', route: `${BASE_FRONTEND}` },
        { text: 'TMS' },
        { text: 'Tender List', route: `${BASE_FRONTEND}/tender/tender-list` },
        { text: 'Tender Detail', active: true }
      ]
    },
    {
      path: 'tender/mindmap/:id',
      element: <TenderMindmap />,
      metaTitle: 'Tender Mindmap',
      description: 'View tender mindmap visualization.'
    },
    {
      path: '*',
      element: <Error404 />
    }
  ];

  useGlobalTenderSSE();

  return (
    <>
      <Routes>
        {APP_ROUTES.map(
          ({ path, navbar, metaTitle, description, breadcrumb, element, permission }) => {
            const wrappedElement =
              navbar === 'tender' ? (
                <AdminPanelLayout
                  title={metaTitle}
                  description={description}
                  breadcrumb={breadcrumb}
                  permission={permission}>
                  {element}
                </AdminPanelLayout>
              ) : (
                element
              );

            return (
              <Route
                key={path}
                path={`/frontend/${path}`}
                element={
                  <>
                    <MetaTag title={metaTitle} />
                    {wrappedElement}
                  </>
                }
              />
            );
          }
        )}
      </Routes>

      {/* ✅ GLOBAL UI HERE */}
      <TenderProcessingFloatingCard />
    </>
  );
};

export default App;
