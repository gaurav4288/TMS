import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardTitle } from '@/components/ui/card';
import {
  Form,
  FormField,
  FormItem,
  FormLabel,
  FormControl,
  FormMessage
} from '@/components/ui/form';

import { TenderSchema } from '@/validation/tender.schema';

import FormFieldRenderer from '@/components/tms/FormFieldRenderer';

import { useCreateTenderByDoc } from '@/hooks/useTender';
import { useToast } from '@/hooks/useToast';
import { BASE_FRONTEND, TENDER_FIELDS } from '@/utils/constants';

import { useNavigate } from 'react-router-dom';
import { useEffect } from 'react';

export default function CreateTender() {
  const toast = useToast();
  const navigate = useNavigate();
  const { mutate: createTender, isPending } = useCreateTenderByDoc();

  const defaultValues = TENDER_FIELDS.reduce((acc, field) => {
    if (field.type === 'address_india') {
      acc[field.name] = { address: '', state: '', pincode: '' };
    } else if (field.type === 'checkbox') {
      acc[field.name] = false;
    } else {
      acc[field.name] = '';
    }
    return acc;
  }, {});

  const form = useForm({
    resolver: zodResolver(TenderSchema),
    defaultValues,
    mode: 'onSubmit',
    reValidateMode: 'onSubmit'
  });

  const emdValue = form.watch('emd_value');

  useEffect(() => {
    if (!emdValue) {
      form.setValue('tender_value', '', {
        shouldDirty: true,
        shouldValidate: false
      });
      return;
    }

    const calculated = Number(emdValue) * 20;

    if (isNaN(calculated)) return;

    form.setValue('tender_value', String(calculated), {
      shouldDirty: true,
      shouldValidate: false
    });
  }, [emdValue]);

  const onSubmit = (values) => {
    const { location, ...rest } = values;

    const payload = {
      ...rest,
      address: location?.address || '',
      pincode: location?.pincode || '',
      state: location?.state || ''
    };

    createTender(payload, {
      onSuccess: () => {
        toast.success('Tender Created Successfully', 'Your tender has been created.');
        form.reset();
        navigate(`${BASE_FRONTEND}/tender/tender-list`);
      },
      onError: (error) => {
        toast.error(
          'Error Creating Tender',
          error?.message || 'Something went wrong while creating the tender.'
        );
      }
    });
  };

  return (
    <div className="max-w-xl mx-auto mt-8 space-y-6">
      {/* Card */}
      <Card className="overflow-hidden shadow-sm border border-gray-200">
        {/* Gradient Header */}
        <div className="p-4 bg-indigo-600 rounded-t-lg">
          <CardTitle className="text-white text-lg">Create New Tender</CardTitle>
        </div>

        {/* Form Body */}
        <CardContent className="p-6">
          <Form {...form}>
            <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
              {TENDER_FIELDS.map((f) => (
                <FormField
                  key={f.name}
                  control={form.control}
                  name={f.name}
                  render={({ field }) => (
                    <FormItem
                      className={`space-y-1 ${f.type === 'textarea' ? 'md:col-span-2' : ''}`}>
                      {f.type !== 'checkbox' && (
                        <FormLabel className="text-sm font-medium">{f.label}</FormLabel>
                      )}
                      <FormControl>
                        <FormFieldRenderer
                          type={f.type}
                          icon={f.icon}
                          field={{
                            ...field,
                            onChange: (e) => {
                              field.onChange(e);
                              form.clearErrors(f.name);
                            }
                          }}
                          label={f.label}
                          options={f.options}
                          placeholder={f.placeholder}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              ))}

              <Button
                type="submit"
                disabled={isPending}
                className="w-full bg-indigo-600 hover:bg-indigo-700 text-white text-sm h-9">
                {isPending ? 'Creating Tender...' : 'Create Tender'}
              </Button>
            </form>
          </Form>
        </CardContent>
      </Card>
    </div>
  );
}
