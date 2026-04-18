import { useTenderProcessingStore } from '@/stores/useTenderProcessingStore';
import { useEffect, useRef } from 'react';

export function useGlobalTenderSSE() {
  const { activeTenders, updateProgress, removeProcessing } = useTenderProcessingStore();
  const connectionsRef = useRef({});

  useEffect(() => {
    const activeTenderIds = Object.keys(activeTenders);

    // Start SSE for new tenders
    activeTenderIds.forEach((id) => {
      // Skip if already connected
      if (connectionsRef.current[id]) {
        return;
      }

      const es = new EventSource(`/document_data_bot/tenders/progress_stream/?job_id=${id}`);

      connectionsRef.current[id] = es;

      es.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);

          // Skip 'connected' type
          if (data.type === 'connected') {
            return;
          }

          // Update store for progress/complete
          if (data.type === 'progress' || data.type === 'complete') {
            updateProgress(id, {
              status: data.status,
              step: data.step
            });
          }

          // Close on completion
          if (data.type === 'complete' || data.status === 'completed' || data.status === 'failed') {
            es.close();
            delete connectionsRef.current[id];

            // Remove from UI after 5 seconds
            setTimeout(() => {
              removeProcessing(id);
            }, 5000);
          }
        } catch (error) {
          console.error(`[SSE] ❌ Parse error ${id}:`, error);
        }
      };

      es.onerror = (error) => {
        console.error(`[SSE] ❌ Connection error ${id}:`, error);
        es.close();
        delete connectionsRef.current[id];

        // Update status to error
        updateProgress(id, {
          status: 'failed',
          step: 'Connection error'
        });

        setTimeout(() => {
          removeProcessing(id);
        }, 5000);
      };
    });

    // Cleanup removed tenders
    Object.keys(connectionsRef.current).forEach((id) => {
      if (!activeTenderIds.includes(id)) {
        connectionsRef.current[id].close();
        delete connectionsRef.current[id];
      }
    });

    // Cleanup on unmount
    return () => {
      Object.values(connectionsRef.current).forEach((es) => es.close());
      connectionsRef.current = {};
    };
  }, [Object.keys(activeTenders).join(',')]);

  return null;
}
