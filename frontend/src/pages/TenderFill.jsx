// ============================================
// FILE: src/pages/TenderFill.jsx
// ============================================

import { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useForm, FormProvider } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';

import { useGetTenderById, useUpdateTenderStage } from '@/hooks/useTender';
import { useToast } from '@/hooks/useToast';
import { useDynamicFormValidation } from '@/hooks/useDynamicFormValidation';

import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import {
  Loader2,
  CheckCircle2,
  Lock,
  AlertTriangle,
  Save,
  Send,
  ArrowLeft,
  XCircle,
  FileText
} from 'lucide-react';

import DynamicForm from '@/components/tms/DynamicForm';
import CommentModal from '@/components/tms/CommentModal';
import { BASE_FRONTEND } from '@/utils/constants';
import { Switch } from '@/components/ui/switch';
import { Label } from '@/components/ui/label';
import { DeadlineModal } from '@/components/tms/DeadlineModal';

// FLATTENER
const flatten = (obj, parent = '', res = {}) => {
  for (const key in obj) {
    const path = parent ? `${parent}.${key}` : key;

    if (Array.isArray(obj[key])) {
      obj[key].forEach((v, i) => flatten(v, `${path}[${i}]`, res));
    } else if (obj[key] !== null && typeof obj[key] === 'object') {
      flatten(obj[key], path, res);
    } else {
      res[path] = obj[key];
    }
  }
  return res;
};

export default function TenderFill() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { data: tender, isLoading, refetch } = useGetTenderById(id);
  const { mutate: updateStage } = useUpdateTenderStage();
  const toast = useToast();
  const { validateForm } = useDynamicFormValidation();

  const [activeStage, setActiveStage] = useState(null);
  const [actionModalOpen, setActionModalOpen] = useState(false);
  const [modalAction, setModalAction] = useState(null);
  const [validationType, setValidationType] = useState('submit');
  const [fieldEditMode, setFieldEditMode] = useState(false);
  const [deadlineModalOpen, setDeadlineModalOpen] = useState(false);

  // Initialize form with dynamic resolver based on validationType
  const methods = useForm({
    defaultValues: {},
    resolver: async (data, context, options) => {
      if (!activeStage || !tender?.form_metadata?.[activeStage]) {
        return { values: data, errors: {} };
      }

      const schema = validateForm(
        { ...tender.form_metadata[activeStage], key: activeStage },
        validationType
      );

      return zodResolver(schema)(data, context, options);
    },
    mode: 'onSubmit',
    reValidateMode: 'onSubmit'
  });

  // Reset form values when stage data loads
  useEffect(() => {
    if (!tender || !activeStage) return;
    const stageValues = tender.stage_data?.[activeStage]?.data || [];
    methods.reset({ fields: stageValues });
    setFieldEditMode(false);
  }, [tender, activeStage]);

  if (isLoading)
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <Loader2 size={40} className="animate-spin text-blue-500" />
        <p className="mt-3 text-gray-500 text-sm">Loading tender details...</p>
      </div>
    );

  const formMetadata = tender.form_metadata;
  const stageData = tender.stage_data;
  const activeStages = tender.active_stages;
  const tenderRejected = tender.status === 'rejected';
  const sorted = Object.entries(formMetadata).sort((a, b) => a[1].order - b[1].order);

  const isStageLocked = (key) => {
    const st = stageData[key]?.status;
    return tenderRejected || st === 'submitted' || st === 'rejected';
  };

  // SAVE handler - NO validation needed
  const sendSave = async () => {
    setValidationType('save');

    // Wait for resolver to update
    await new Promise((resolve) => setTimeout(resolve, 0));

    const newValues = flatten(methods.getValues());
    const prevValues = flatten({ fields: tender.stage_data[activeStage]?.data || [] });

    let changed = {};
    for (const k in newValues) {
      if (newValues[k] !== prevValues[k]) changed[k] = newValues[k];
    }

    updateStage(
      { id, data: { stage_key: activeStage, action_type: 'save', data: changed } },
      {
        onSuccess: () => {
          toast.success('Saved successfully');
          refetch();
        },
        onError: (error) => {
          toast.error('Failed to save changes');
        }
      }
    );
  };

  const handleAutoSave = async () => {
    await sendSave()
  };

  const saveDeadline = async (newDeadline) => {
    if (!newDeadline) {
      toast.error('Please select a valid deadline');
      return;
    }

    updateStage(
      {
        id,
        data: {
          stage_key: activeStage,
          action_type: 'update_deadline',
          new_deadline: newDeadline
        }
      },
      {
        onSuccess: () => {
          toast.success('Deadline updated successfully');
          setDeadlineModalOpen(false);
          refetch();
        },
        onError: () => {
          toast.error('Failed to update deadline');
        }
      }
    );
  };

  // SUBMIT / REJECT / SEND BACK - WITH validation
  const doAction = async (type, comment = null) => {
    setValidationType(type);
    await new Promise((resolve) => setTimeout(resolve, 0));

    if (type === 'submit') {
      const isValid = await methods.trigger();

      if (!isValid) {
        toast.error('Please complete all required fields before submitting');

        const firstError = document.querySelector('[class*="error-shake"]');
        if (firstError) {
          firstError.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
        return;
      }
    }

    const newValues = flatten(methods.getValues());
    const prevValues = flatten({ fields: tender.stage_data[activeStage]?.data || [] });

    let changed = {};
    for (const k in newValues) {
      if (newValues[k] !== prevValues[k]) changed[k] = newValues[k];
    }

    updateStage(
      {
        id,
        data: {
          stage_key: activeStage,
          action_type: type,
          data: changed,
          ...(comment ? { comment } : {})
        }
      },
      {
        onSuccess: () => {
          toast.success('Action completed successfully');
          setActionModalOpen(false);
          refetch().then((fresh) => {
            const updated = fresh.data.stage_data?.[activeStage]?.data || [];
            methods.reset({ fields: updated });
          });
          navigate(`${BASE_FRONTEND}/tender/logbook`);
        },
        onError: (error) => {
          toast.error(`Failed to ${type} stage`);
        }
      }
    );
  };

  const getDeadlineStyle = (deadline) => {
    if (!deadline) return { text: 'No Deadline', className: 'text-gray-200' };

    const d = new Date(deadline);
    const now = new Date();
    const diff = d - now; // milliseconds

    if (diff < 0) {
      return {
        text: `${d.toLocaleString()} (Expired)`,
        className: 'text-red-300 font-semibold'
      };
    }

    const hoursLeft = diff / (1000 * 60 * 60);

    if (hoursLeft <= 24) {
      return {
        text: `${d.toLocaleString()} (Due Soon)`,
        className: 'text-yellow-200 font-semibold'
      };
    }

    return {
      text: d.toLocaleString(),
      className: 'text-green-200 font-semibold'
    };
  };

  const createSharedField = ({ label, shared_stages }) => {
    updateStage({
      id,
      data: {
        stage_key: activeStage,
        action_type: 'add_shared_field',
        label,
        shared_stages
      }
    });
  };

  return (
    <div className="min-h-screen">
      <div className="max-w-6xl mx-auto p-4 space-y-6">
        {/* TENDER INFO CARD */}
        <Card className="overflow-hidden">
          <div className="p-4 bg-gradient-to-r from-indigo-500 to-purple-600">
            <CardTitle className="text-white text-lg">Tender Details</CardTitle>
            <p className="text-indigo-100 text-sm mt-0.5">{tender.title}</p>
          </div>

          <CardContent className="p-4 text-sm text-gray-700 space-y-2">
            <div className="grid md:grid-cols-2 gap-y-2 gap-x-6">
              <div>
                <p className="font-medium text-gray-500 text-xs">Tender Number</p>
                <p className="font-semibold">{tender.tender_number || 'N/A'}</p>
              </div>
              <div>
                <p className="font-medium text-gray-500 text-xs">Source Portal</p>
                <p className="font-semibold">{tender.source_portal || 'N/A'}</p>
              </div>
              <div>
                <p className="font-medium text-gray-500 text-xs">Opening Date</p>
                <p className="font-semibold">
                  {tender.opening_date ? new Date(tender.opening_date).toLocaleString() : 'N/A'}
                </p>
              </div>
              <div>
                <p className="font-medium text-gray-500 text-xs">Closing Date</p>
                <p className="font-semibold">
                  {tender.closing_date ? new Date(tender.closing_date).toLocaleString() : 'N/A'}
                </p>
              </div>
              <div>
                <p className="font-medium text-gray-500 text-xs">Deadline</p>
                <p className="font-semibold">
                  {tender.deadline ? new Date(tender.deadline).toLocaleString() : 'N/A'}
                </p>
              </div>
              <div>
                <p className="font-medium text-gray-500 text-xs">Location</p>
                <p className="font-semibold">{tender.address || 'N/A'}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* REJECT WARNING */}
        {tenderRejected && (
          <Card className="border border-red-300">
            <CardContent className="p-3 flex gap-3 text-red-700">
              <AlertTriangle size={18} className="mt-1" />
              <div>
                <p className="font-semibold text-sm">Tender Rejected</p>
                <p className="text-xs">This tender cannot be modified.</p>
              </div>
            </CardContent>
          </Card>
        )}

        {/* STAGE NAVIGATION */}
        <Card>
          <div className="p-4 bg-gradient-to-r from-indigo-500 to-purple-600 rounded-t-lg">
            <CardTitle className="text-white text-base">Workflow Stages</CardTitle>
          </div>
          <CardContent className="p-4">
            <div className="grid md:grid-cols-3 gap-3">
              {sorted.map(([key, meta]) => {
                const locked = isStageLocked(key);
                const clickable = activeStages.includes(key) && !locked;
                const isActive = activeStage === key;
                const isCompleted = stageData[key]?.completed;

                return (
                  <button
                    key={key}
                    disabled={!clickable}
                    onClick={() => setActiveStage(key)}
                    className={`
                      rounded-lg p-3 text-left transition-all
                      ${
                        isActive
                          ? 'bg-gradient-to-br from-indigo-500 to-purple-600 text-white shadow-md scale-[1.02]'
                          : clickable
                            ? 'bg-white border border-gray-200 hover:border-indigo-400 hover:shadow-sm'
                            : 'bg-gray-100 border border-gray-200 text-gray-400'
                      }
                    `}>
                    <div className="flex items-center gap-2">
                      <div
                        className={`
                          h-8 w-8 rounded-md flex items-center justify-center
                          ${
                            isActive
                              ? 'bg-white/20'
                              : isCompleted
                                ? 'bg-green-100'
                                : locked
                                  ? 'bg-gray-200'
                                  : 'bg-indigo-50'
                          }
                        `}>
                        {isCompleted && (
                          <CheckCircle2
                            size={18}
                            className={isActive ? 'text-white' : 'text-green-600'}
                          />
                        )}
                        {locked && !isCompleted && (
                          <Lock size={16} className={isActive ? 'text-white' : 'text-gray-500'} />
                        )}
                        {!locked && !isCompleted && (
                          <div
                            className={`h-2.5 w-2.5 rounded-full ${
                              isActive ? 'bg-white' : 'bg-indigo-600'
                            }`}></div>
                        )}
                      </div>

                      <div className="flex-1 min-w-0">
                        <p
                          className={`font-semibold text-sm truncate ${
                            isActive ? 'text-white' : ''
                          }`}>
                          {meta.label}
                        </p>
                        <p className={`text-xs ${isActive ? 'text-indigo-100' : 'text-gray-500'}`}>
                          {isCompleted
                            ? 'Completed'
                            : locked
                              ? 'Locked'
                              : clickable
                                ? 'Available'
                                : 'Pending'}
                        </p>
                      </div>
                    </div>
                  </button>
                );
              })}
            </div>
          </CardContent>
        </Card>

        {/* FORM CONTENT */}
        {activeStage ? (
          <Card className="border border-gray-200 overflow-hidden">
            <div className="p-4 bg-gradient-to-r from-indigo-500 to-purple-600 rounded-t-lg flex items-center justify-between">
              <div>
                <h2 className="text-lg font-semibold text-white">
                  {formMetadata[activeStage].label}
                </h2>

                {/* DEADLINE DISPLAY */}
                {stageData?.[activeStage]?.deadline &&
                  (() => {
                    const { text, className } = getDeadlineStyle(stageData[activeStage].deadline);
                    return <p className={`text-xs mt-1 ${className}`}>Deadline: {text}</p>;
                  })()}

                <p className="text-indigo-100 text-xs mt-1">Complete the fields below</p>
              </div>

              <div className="flex items-center gap-3">
                {/* FIELD EDIT MODE SWITCH */}
                {formMetadata[activeStage].is_supervisor && (
                  <>
                    <Label htmlFor="field-edit-mode" className="text-white text-xs">
                      Field Edit Mode
                    </Label>

                    <Switch
                      variant="white"
                      checked={fieldEditMode}
                      onCheckedChange={setFieldEditMode}
                    />

                    {/* CHANGE DEADLINE BUTTON */}
                    <Button
                      size="sm"
                      onClick={() => setDeadlineModalOpen(true)}
                      className="bg-white text-indigo-700 hover:bg-indigo-100 text-xs">
                      Change Deadline
                    </Button>
                  </>
                )}
              </div>
            </div>

            <CardContent className="p-5">
              <FormProvider {...methods}>
                <DynamicForm
                  stageMeta={{ ...formMetadata[activeStage], key: activeStage }}
                  disabled={isStageLocked(activeStage)}
                  isSupervisor={fieldEditMode}
                  onCreateSharedField={createSharedField}
                  documentId={id}
                  appName="tender_management"
                  onAutoSave={handleAutoSave}
                  onAddField={(action, path, f) =>
                    updateStage({
                      id,
                      data: {
                        stage_key: activeStage,
                        action_type: action === 'delete' ? 'delete_field' : 'add_field',
                        field_path: path,
                        ...(action === 'add' ? { new_field: f } : {})
                      }
                    })
                  }
                />
              </FormProvider>

              {!isStageLocked(activeStage) && (
                <div className="flex flex-wrap gap-2 justify-end mt-6 pt-4 border-t border-gray-200">
                  <Button
                    variant="secondary"
                    onClick={sendSave}
                    className="flex items-center gap-1.5 text-sm px-3 py-1.5">
                    <Save size={16} />
                    Save
                  </Button>

                  {formMetadata[activeStage]?.actions?.submit && (
                    <Button
                      onClick={() => doAction('submit')}
                      className="flex items-center gap-1.5 text-sm px-3 py-1.5 bg-green-600 hover:bg-green-700 text-white">
                      <Send size={16} />
                      Submit
                    </Button>
                  )}

                  {formMetadata[activeStage]?.actions?.reject && (
                    <Button
                      variant="destructive"
                      onClick={() => {
                        setModalAction('reject');
                        setActionModalOpen(true);
                      }}
                      className="flex items-center gap-1.5 text-sm px-3 py-1.5">
                      <XCircle size={16} />
                      Reject
                    </Button>
                  )}

                  {formMetadata[activeStage]?.actions?.send_back && (
                    <Button
                      variant="outline"
                      onClick={() => {
                        setModalAction('send_back');
                        setActionModalOpen(true);
                      }}
                      className="flex items-center gap-1.5 text-sm px-3 py-1.5">
                      <ArrowLeft size={16} />
                      Send Back
                    </Button>
                  )}
                </div>
              )}
            </CardContent>
          </Card>
        ) : (
          <Card className="border border-dashed border-gray-300">
            <CardContent className="p-10 text-center">
              <div className="inline-flex items-center justify-center h-14 w-14 bg-indigo-100 rounded-full mb-3">
                <FileText size={28} className="text-indigo-600" />
              </div>
              <h3 className="text-lg font-semibold text-gray-800 mb-1">No Stage Selected</h3>
              <p className="text-gray-500 text-sm">Select a stage to begin.</p>
            </CardContent>
          </Card>
        )}

        <CommentModal
          open={actionModalOpen}
          onClose={() => setActionModalOpen(false)}
          actionType={modalAction}
          onSubmit={(c) => doAction(modalAction, c)}
        />
        <DeadlineModal
          open={deadlineModalOpen}
          onClose={() => setDeadlineModalOpen(false)}
          currentDeadline={tender.stage_data?.[activeStage]?.deadline}
          onSave={saveDeadline}
        />
      </div>
    </div>
  );
}
