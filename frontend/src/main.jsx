import { StrictMode } from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter as Router } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { HeadProvider } from 'react-head';
import App from './App';
import { Toaster } from './components/ui/sonner';

export const queryClient = new QueryClient();

ReactDOM.createRoot(document.getElementById('root')).render(
  <StrictMode>
    <HeadProvider>
      <QueryClientProvider client={queryClient}>
        <Router>
          <Toaster position="top-right" richColors />
          <App />
        </Router>
      </QueryClientProvider>
    </HeadProvider>
  </StrictMode>
);
