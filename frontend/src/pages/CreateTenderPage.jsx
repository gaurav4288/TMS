import { FileText, PenSquare } from 'lucide-react';

import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import CreateTender from '@/components/tms/CreateTender';
import UploadTenderDocument from '@/components/tms/UploadTenderDocument';

const NAVBAR_HEIGHT = 57;

export default function CreateTenderPage() {
  return (
    <div className="relative">
      <Tabs defaultValue="manual" className="w-full">
        {/* STICKY WRAPPER */}
        <div className="sticky z-40 bg-background" style={{ top: NAVBAR_HEIGHT }}>
          <TabsList className="grid grid-cols-2 bg-muted w-full rounded-none">
            <TabsTrigger
              value="manual"
              className="flex items-center gap-2 data-[state=active]:text-indigo-600">
              <PenSquare size={16} />
              Create Manually
            </TabsTrigger>

            <TabsTrigger
              value="upload"
              className="flex items-center gap-2 data-[state=active]:text-indigo-600">
              <FileText size={16} />
              Upload Document
            </TabsTrigger>
          </TabsList>
        </div>

        {/* CONTENT */}
        <div className="mt-6">
          <TabsContent value="manual">
            <CreateTender />
          </TabsContent>

          <TabsContent value="upload">
            <UploadTenderDocument />
          </TabsContent>
        </div>
      </Tabs>
    </div>
  );
}
