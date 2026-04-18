import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger
} from '@/components/ui/dialog';

import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { ScrollArea } from '@/components/ui/scroll-area';

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow
} from '@/components/ui/table';

import { Upload, Trash2, FileIcon, Image as ImageIcon, FileText, Loader2 } from 'lucide-react';

import { useUploadDocument, useDeleteDocument } from '@/hooks/useDocumentUpload';

export default function DocumentUpload({
  fieldName,
  documentId,
  label,
  value = [],
  onChange,
  disabled,
  maxDocument = 5,
  appName,
  onAutoSave // OPTIONAL
}) {
  const uploadMutation = useUploadDocument();
  const deleteMutation = useDeleteDocument();

  const handleUpload = (e) => {
    const files = e.target.files;
    if (!files?.length) return;

    const fd = new FormData();
    for (let f of files) fd.append('uploaded_files', f);

    uploadMutation.mutate(
      { fieldName, documentId, appName, formData: fd },
      {
        onSuccess: (res) => {
          const updated = [...value, ...res.data];
          onChange(updated);
          // 👉 OPTIONAL AUTOSAVE
          if (onAutoSave) onAutoSave();
        }
      }
    );
  };

  const handleDelete = (encodedName) => {
    deleteMutation.mutate(
      { fieldName, documentId, encodedName, appName },
      {
        onSuccess: () => {
          const updated = value.filter((d) => d.document_encoded_name !== encodedName);
          onChange(updated);
          // 👉 OPTIONAL AUTOSAVE
          if (onAutoSave) onAutoSave();
        }
      }
    );
  };

  const getIcon = (name) => {
    const ext = name.toLowerCase();

    if (ext.endsWith('.png') || ext.endsWith('.jpg') || ext.endsWith('.jpeg')) {
      return <ImageIcon className="text-blue-500" size={20} />;
    }

    if (ext.endsWith('.pdf')) {
      return <FileText className="text-red-500" size={20} />;
    }

    return <FileIcon className="text-slate-600" size={20} />;
  };

  return (
    <>
      <Dialog>
        <DialogTrigger asChild>
          <Button
            variant="secondary"
            disabled={disabled}
            className="gap-2 px-4 border shadow-sm bg-white hover:bg-slate-100">
            <Upload size={18} /> Manage Files
          </Button>
        </DialogTrigger>

        <DialogContent className="max-w-3xl rounded-xl shadow-2xl border bg-white backdrop-blur-md animate-in fade-in duration-200">
          <DialogHeader>
            <DialogTitle className="text-xl font-semibold text-slate-700 tracking-wide">
              {label}
            </DialogTitle>
          </DialogHeader>

          <div className="space-y-5 mt-3">
            {/* UPLOAD SECTION */}
            {!disabled && value.length < maxDocument && (
              <div className="p-5 border rounded-xl bg-gradient-to-br from-slate-50 to-white shadow-inner hover:shadow-sm transition-all">
                <label className="text-sm font-medium block mb-2 text-slate-700">
                  Upload documents
                </label>

                <div className="flex items-center gap-4">
                  <Input
                    type="file"
                    multiple
                    disabled={uploadMutation.isPending}
                    onChange={handleUpload}
                    className="cursor-pointer border-slate-300"
                  />

                  {uploadMutation.isPending && (
                    <Loader2 className="animate-spin text-blue-600" size={20} />
                  )}
                </div>
              </div>
            )}

            {/* TABLE */}
            <div className="border rounded-xl bg-white shadow-sm">
              <ScrollArea className="max-h-80 rounded-b-xl">
                <Table>
                  <TableHeader className="bg-slate-100/80 backdrop-blur-sm">
                    <TableRow>
                      <TableHead className="w-20 text-center text-slate-600 font-medium">
                        #
                      </TableHead>
                      <TableHead className="text-slate-600 font-medium">Document Name</TableHead>
                      <TableHead className="w-24 text-center text-slate-600 font-medium">
                        Action
                      </TableHead>
                    </TableRow>
                  </TableHeader>

                  <TableBody>
                    {value.length === 0 ? (
                      <TableRow>
                        <TableCell colSpan={3} className="py-10 text-center text-slate-500">
                          <div className="flex flex-col items-center gap-2">
                            <FileIcon className="text-slate-300" size={34} />
                            <p>No documents uploaded</p>
                          </div>
                        </TableCell>
                      </TableRow>
                    ) : (
                      value.map((doc, index) => (
                        <TableRow
                          key={doc.document_encoded_name}
                          className="hover:bg-slate-50 transition-all">
                          <TableCell className="text-center font-medium text-slate-700">
                            {index + 1}
                          </TableCell>

                          <TableCell>
                            <div
                              className="flex items-center gap-3 text-blue-600 hover:underline cursor-pointer"
                              onClick={() => window.open(doc.document_url)}>
                              {getIcon(doc.document_name)}
                              <span className="text-sm font-medium">{doc.document_name}</span>
                            </div>
                          </TableCell>

                          <TableCell className="text-center">
                            {!disabled ? (
                              deleteMutation.isPending ? (
                                <Loader2
                                  size={18}
                                  className="animate-spin text-slate-500 mx-auto"
                                />
                              ) : (
                                <Trash2
                                  size={18}
                                  className="text-red-500 hover:text-red-700 cursor-pointer transition-all"
                                  onClick={() => handleDelete(doc.document_encoded_name)}
                                />
                              )
                            ) : (
                              <span className="text-slate-400 text-sm">N/A</span>
                            )}
                          </TableCell>
                        </TableRow>
                      ))
                    )}
                  </TableBody>
                </Table>
              </ScrollArea>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </>
  );
}
