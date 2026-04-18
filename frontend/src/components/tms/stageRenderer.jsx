import {
  CheckCircle,
  Settings,
  Phone,
  FileText,
  Package,
  FileCheck,
  IndianRupee,
  Eye,
  AlertCircle,
  XCircle,
  Redo2,
  RefreshCcw
} from 'lucide-react';

export const stageIcon = {
  tender_checklist: CheckCircle,
  tender_technical: Settings,
  customer_connection: Phone,
  tender_supply_chain: Package,
  price_filling: IndianRupee,
  final_submission: FileCheck
};

export const pickIcon = (stage) => {
  return stageIcon[stage] || FileText;
};

export const extractStageSummary = (stageKey, metadata, stageData) => {
  if (!metadata || !stageData) return null;

  const meta = metadata[stageKey];
  const data = stageData[stageKey];
  if (!meta || !data) return null;

  return {
    type: 'tenderStage',
    label: meta.label,
    status: data.status,
    completed: data.completed,
    fields: data.data, // direct field list
    metaFields: meta.fields // to know type of field
  };
};

// 🔥 Recursively find meta info by label
const findMetaField = (metaFields, label) => {
  for (const meta of metaFields) {
    if (meta.label === label) return meta;
    if (meta.children && meta.children.length > 0) {
      const found = findMetaField(meta.children, label);
      if (found) return found;
    }
  }
  return null;
};

export const FieldRenderer = ({ field, metaField, mode }) => {
  const hasChildren = Array.isArray(field.children) && field.children.length > 0;

  if (!metaField && field.__metaRoot) {
    metaField = findMetaField(field.__metaRoot, field.name);
  }

  const type = metaField?.type;

  const getValueColor = () => {
    if (type === 'checkbox') return field.value ? 'text-green-700' : 'text-red-600';
    if (type === 'number') return 'text-amber-700';
    if (type === 'text') return 'text-indigo-700';
    if (type === 'textarea') return 'text-blue-700';
    if (type === 'file') return 'text-purple-700';
    return 'text-slate-700';
  };

  const FileChip = ({ url, name }) => (
    <a
      href={url}
      target="_blank"
      rel="noopener noreferrer"
      className={cn(
        'flex items-center gap-2 rounded-md border px-3 py-1.5',
        'bg-slate-50 hover:bg-slate-100 hover:shadow-sm',
        'transition text-purple-700 text-xs max-w-[180px] truncate'
      )}>
      <FileText className="w-4 h-4 text-purple-600" />
      <span className="truncate">{name}</span>
    </a>
  );

  const renderFileField = (value) => {
    if (!value || value === '' || (Array.isArray(value) && value.length === 0)) {
      return <i className="text-slate-400">No file</i>;
    }

    if (Array.isArray(value)) {
      return (
        <ScrollArea className="max-h-24 max-w-[260px] overflow-auto">
          <div className="flex flex-wrap gap-2 justify-end">
            {value.map((file, i) => (
              <FileChip
                key={i}
                url={file.document_url}
                name={file.document_name || file.document_encoded_name}
              />
            ))}
          </div>
        </ScrollArea>
      );
    }

    if (typeof value === 'string') {
      return <FileChip url={value} name={value.split('/').pop()} />;
    }

    if (typeof value === 'object' && value.document_url) {
      return (
        <FileChip
          url={value.document_url}
          name={value.document_name || value.document_encoded_name}
        />
      );
    }

    return <i className="text-slate-400">Invalid file</i>;
  };

  return (
    <div className="p-3 border rounded-lg bg-white space-y-2">
      <div className="flex items-center justify-between gap-4">
        <span className="font-medium text-sm">{field.name}</span>

        <span className={cn('text-sm flex flex-wrap justify-end', getValueColor())}>
          {type === 'checkbox' ? (
            field.value ? (
              'Yes'
            ) : (
              'No'
            )
          ) : type === 'file' ? (
            renderFileField(field.value)
          ) : field.value ? (
            field.value
          ) : (
            <i className="text-slate-400">No value</i>
          )}
        </span>
      </div>

      {hasChildren && (
        <div className="ml-4 pl-3 border-l-2 border-slate-300 space-y-2">
          {field.children.map((child, i) => (
            <FieldRenderer
              key={i}
              field={{
                ...child,
                __metaRoot: field.__metaRoot || metaField?.children || []
              }}
              metaField={null}
              mode={mode}
            />
          ))}
        </div>
      )}
    </div>
  );
};

const STATUS_ICONS = {
  submitted: CheckCircle,
  in_progress: AlertCircle,
  rejected: XCircle,
  sent_back: Redo2,
  reopened: RefreshCcw
};

const STATUS_COLORS = {
  submitted: {
    bg: 'bg-emerald-50',
    text: 'text-emerald-600'
  },
  in_progress: {
    bg: 'bg-indigo-50',
    text: 'text-indigo-600'
  },
  rejected: {
    bg: 'bg-red-50',
    text: 'text-red-600'
  },
  sent_back: {
    bg: 'bg-orange-50',
    text: 'text-orange-600'
  },
  reopened: {
    bg: 'bg-purple-50',
    text: 'text-purple-600'
  }
};

export const StageRenderer = ({ sectionData, mode = 'preview' }) => {
  if (!sectionData) {
    return <div className="text-muted-foreground italic text-xs p-2">No data</div>;
  }

  const statusKey = sectionData.status?.toLowerCase();
  const StatusIcon = STATUS_ICONS[statusKey] || CheckCircle;
  const statusColor = STATUS_COLORS[statusKey] || {
    bg: 'bg-slate-100',
    text: 'text-slate-600'
  };

  if (mode === 'preview') {
    return (
      <div className="flex flex-col gap-2 text-xs">
        <div className="flex items-center gap-2">
          <div
            className={`
      w-5 h-5 rounded-full 
      flex items-center justify-center shadow-inner
      ${statusColor.bg} ${statusColor.text}
    `}>
            <StatusIcon className="w-3 h-3" />
          </div>

          <span className="text-slate-600 font-medium">{sectionData.fields.length} fields</span>
        </div>

        <div
          className={`
            inline-block px-2 py-[3px] rounded-full
            text-[10px] font-semibold tracking-wide
            border ${statusColor.text} ${statusColor.bg} border-opacity-40
          `}>
          {snakeToPascalCase(sectionData.status)}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4 animate-in fade-in slide-in-from-bottom-1 duration-200">
      {sectionData.fields.map((field, index) => {
        const metaField = sectionData.metaFields.find((m) => m.label === field.name);

        return (
          <FieldRenderer
            key={index}
            field={{ ...field, __metaRoot: sectionData.metaFields }}
            metaField={metaField}
            mode="full"
          />
        );
      })}
    </div>
  );
};

import {
  Dialog,
  DialogTrigger,
  DialogContent,
  DialogHeader,
  DialogTitle
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { snakeToPascalCase } from '@/utils/utils';
import { ScrollArea } from '../ui/scroll-area';
import { cn } from '@/lib/utils';

export const StageDataDialog = ({ stageKey, sectionData, tender }) => {
  const Icon = pickIcon(stageKey);

  return (
    <Dialog>
      <DialogTrigger asChild>
        <Button
          variant="ghost"
          className="h-auto p-3 w-full justify-start border bg-white hover:bg-slate-50">
          <div className="flex items-center gap-3 w-full">
            <div className="w-8 h-8 rounded-full bg-slate-100 flex items-center justify-center">
              <Eye className="w-4 h-4 text-slate-600" />
            </div>

            <div className="flex-1">
              <StageRenderer sectionData={sectionData} mode="preview" />
            </div>
          </div>
        </Button>
      </DialogTrigger>

      <DialogContent className="max-w-4xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Icon className="w-5 h-5 text-primary" />
            {sectionData.label}
            <Badge variant="secondary" className="ml-2">
              {tender.title}
            </Badge>
          </DialogTitle>
        </DialogHeader>

        <StageRenderer sectionData={sectionData} mode="full" />
      </DialogContent>
    </Dialog>
  );
};
