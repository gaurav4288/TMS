import { useState } from 'react';
import { Upload, FileText } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardTitle } from '@/components/ui/card';
import { useToast } from '@/hooks/useToast';

import { useCreateTenderByDoc } from '@/hooks/useTender';
import { useNavigate } from 'react-router-dom';
import { BASE_FRONTEND } from '@/utils/constants';
import { useTenderProcessingStore } from '@/stores/useTenderProcessingStore';

export default function UploadTenderDocument() {
  const navigate = useNavigate();
  const toast = useToast();
  const { mutate: createTender, isPending } = useCreateTenderByDoc();
  const [service, setService] = useState('default');

  const [file, setFile] = useState(null);
  const { startProcessing } = useTenderProcessingStore();

  const handleUpload = () => {
    if (!file) {
      toast.error('No file selected', 'Please upload a tender document.');
      return;
    }

    const formData = new FormData();
    formData.append('file', file);
    if (service !== 'default') {
      formData.append('service', service);
    }

    createTender(formData, {
      onSuccess: (res) => {
        const id = res?.data?.job_id;

        if (id) {
          startProcessing(id);
        }

        toast.success('Processing Started', 'Tender document is being processed in background.');

        setFile(null);

        navigate(`${BASE_FRONTEND}/tender/tender-list`);
      },

      onError: (error) => {
        toast.error('Upload failed', error?.message || 'Unable to upload document.');
      }
    });
  };

  return (
    <Card className="max-w-xl mx-auto mt-8 space-y-6">
      <div className="p-4 bg-indigo-600 rounded-t-lg">
        <CardTitle className="text-white text-lg">Upload Tender Document</CardTitle>
      </div>

      <CardContent className="p-6 space-y-4">
        <label className="flex flex-col items-center justify-center gap-3 border-2 border-dashed rounded-lg p-6 cursor-pointer hover:border-indigo-500 transition">
          <Upload className="text-gray-400" />
          <span className="text-sm text-gray-600">Upload PDF / DOCX / ZIP tender file</span>

          <input
            type="file"
            accept=".pdf,.doc,.docx,.zip"
            className="hidden"
            onChange={(e) => setFile(e.target.files?.[0])}
          />
        </label>

        {file && (
          <div className="space-y-2">
            <div className="flex items-center gap-2 text-sm text-gray-700">
              <FileText size={16} />
              {file.name}
            </div>
            {file.name.toLowerCase().endsWith('.zip') && (
              <p className="text-xs text-blue-600 bg-blue-50 p-2 rounded">
                💡 ZIP file detected - will extract and process all PDF/DOCX files inside
                (supports nested ZIPs)
              </p>
            )}
          </div>
        )}

        {/* Subtle Service Selector */}
        <div className="flex items-center gap-3">
          <Button
            onClick={handleUpload}
            disabled={isPending}
            className="
      flex-1
      bg-indigo-600
      hover:bg-indigo-700
      transition-colors
    ">
            {isPending ? 'Uploading…' : 'Upload & Process'}
          </Button>

          <select
            value={service}
            onChange={(e) => setService(e.target.value)}
            className="
      h-9
      text-xs
      bg-white
      border border-gray-200
      rounded-md
      px-2
      text-gray-500
      hover:border-gray-300
      hover:text-gray-700
      focus:outline-none
      focus:ring-1
      focus:ring-indigo-400
      transition
      cursor-pointer
    ">
            <option value="default">Auto</option>
            <option value="marker">Marker</option>
            <option value="pdfplumber">PDFPlumber</option>
            <option value="docling">Docling</option>
          </select>
        </div>
      </CardContent>
    </Card>
  );
}
