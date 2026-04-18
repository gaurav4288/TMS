import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { useTenderProcessingStore } from '@/stores/useTenderProcessingStore';
import { CheckCircle, AlertCircle, Loader2 } from 'lucide-react';
import { BASE_FRONTEND } from '@/utils/constants';

export default function TenderProcessingFloatingCard() {
  const activeTenders = useTenderProcessingStore((state) => state.activeTenders);
  const entries = Object.entries(activeTenders);

  if (!entries.length) return null;

  const getStatusIcon = (status) => {
    if (status === 'completed') return <CheckCircle className="w-4 h-4 text-green-500" />;
    if (status === 'failed') return <AlertCircle className="w-4 h-4 text-red-500" />;
    return <Loader2 className="w-4 h-4 text-blue-500 animate-spin" />;
  };

  return (
    <div className="fixed bottom-6 right-6 w-96 max-w-[95vw] z-50 space-y-2">
      {entries.map(([id, data]) => {
        return (
          <Card key={id} className="p-4 shadow-lg border-l-4 border-l-indigo-500">
            <div className="flex items-center justify-between mb-2 gap-3">
              <div className="text-sm font-medium">Tender Processing</div>
              {getStatusIcon(data.status)}
            </div>

            <div className="text-xs font-medium text-indigo-600 break-words">{data.step}</div>

            {data.warning && <div className="text-xs text-amber-600 mt-2 break-words">{data.warning}</div>}
            {data.error && <div className="text-xs text-red-500 mt-2 break-words">{data.error}</div>}

            {data.status === 'completed' && (
              <div className="mt-3 flex flex-wrap gap-2">
                {data.tenderId && (
                  <Button size="sm" variant="outline" asChild>
                    <a href={`${BASE_FRONTEND}/tender/tender-detail/${data.tenderId}`} target="_blank" rel="noreferrer">
                      Open Tender
                    </a>
                  </Button>
                )}
              </div>
            )}
          </Card>
        );
      })}
    </div>
  );
}