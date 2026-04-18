import { create } from 'zustand';
import { persist } from 'zustand/middleware';

const COMPLETED_OR_FAILED_TTL_MS = 10 * 1000;
const PROCESSING_STALE_TTL_MS = 60 * 60 * 1000;

const pruneActiveTenders = (activeTenders = {}) => {
  const now = Date.now();

  return Object.fromEntries(
    Object.entries(activeTenders).filter(([, data]) => {
      if (!data) return false;

      const status = data.status;
      const referenceTime = data.lastUpdate || data.startedAt || now;

      if (status === 'completed' || status === 'failed') {
        return now - referenceTime < COMPLETED_OR_FAILED_TTL_MS;
      }

      if (status === 'processing') {
        return now - referenceTime < PROCESSING_STALE_TTL_MS;
      }

      return true;
    })
  );
};

export const useTenderProcessingStore = create(
  persist(
    (set) => ({
      activeTenders: {},

      startProcessing: (id) =>
        set((state) => ({
          activeTenders: {
            ...state.activeTenders,
            [id]: {
              status: 'processing',
              step: 'queued',
              startedAt: Date.now()
            }
          }
        })),

      updateProgress: (id, data) =>
        set((state) => ({
          activeTenders: {
            ...state.activeTenders,
            [id]: {
              ...state.activeTenders[id],
              ...data,
              lastUpdate: Date.now()
            }
          }
        })),

      removeProcessing: (id) =>
        set((state) => {
          const updated = { ...state.activeTenders };
          delete updated[id];
          return { activeTenders: updated };
        })
    }),
    {
      name: 'tender-processing-storage',
      merge: (persistedState, currentState) => {
        const nextState = {
          ...currentState,
          ...(persistedState || {})
        };

        return {
          ...nextState,
          activeTenders: pruneActiveTenders(nextState.activeTenders)
        };
      }
    }
  )
);
