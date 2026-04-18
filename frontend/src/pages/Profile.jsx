'use client';

import { useState, useEffect } from 'react';
import { useGetProfile, useUpdateProfile, useUpdateAvatar } from '@/hooks/useAuth';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { ProfileSchema } from '../validation/profile.schema';

import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage
} from '@/components/ui/form';

import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { useToast } from '@/hooks/useToast';

const ProfilePage = () => {
  const { data: profile, isLoading } = useGetProfile();
  const { mutate: updateProfile } = useUpdateProfile();
  const { mutate: updateAvatar } = useUpdateAvatar();
  const toast = useToast();

  const [avatarPreview, setAvatarPreview] = useState('');

  const form = useForm({
    resolver: zodResolver(ProfileSchema),
    defaultValues: {
      username: '',
      first_name: '',
      last_name: '',
      email: '',
      bio: ''
    }
  });

  // 🧠 Map API fields correctly
  useEffect(() => {
    if (profile) {
      form.reset({
        username: profile.username || '',
        first_name: profile.first_name || '',
        last_name: profile.last_name || '',
        email: profile.email || '',
        bio: profile.profile?.bio || ''
      });

      setAvatarPreview(profile.profile?.avatar || '/media/default.jpg');
    }
  }, [profile]);

  const onSubmit = (values) => {
    const payload = {
      username: values.username,
      first_name: values.first_name,
      last_name: values.last_name,
      email: values.email,
      profile: {
        bio: values.bio
      }
    };

    updateProfile(payload, {
      onSuccess: () => {
        toast.success('Profile updated successfully', 'Your profile information has been saved.');
      },

      onError: (error) => {
        toast.error(
          'Update failed',
          error?.response?.data?.error ||
            error?.message ||
            'Something went wrong while updating profile.'
        );
      }
    });
  };

  const handleAvatarUpload = (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setAvatarPreview(URL.createObjectURL(file));

    const formData = new FormData();
    formData.append('avatar', file);

    updateAvatar(formData, {
      onSuccess: () => {
        toast.success('Avatar updated', 'Your profile picture has been changed.');
      },

      onError: (error) => {
        toast.error(
          'Upload failed',
          error?.response?.data?.error || error?.message || 'Failed to upload avatar.'
        );
      }
    });
  };

  if (isLoading) {
    return <div className="text-center mt-8 text-xl">Loading…</div>;
  }

  return (
    <div className="max-w-3xl mx-auto p-6">
      <h1 className="text-3xl font-bold text-center mb-8">My Profile</h1>

      <Card className="shadow-lg border">
        <CardContent className="p-6">
          {/* Avatar */}
          <div className="flex flex-col items-center mb-6">
            <img
              src={avatarPreview || '/media/default.jpg'}
              alt="User Avatar"
              className="w-32 h-32 rounded-full object-cover border shadow"
            />
            <label className="mt-3 cursor-pointer bg-gray-900 text-white px-4 py-1 rounded-md hover:bg-black">
              Change Avatar
              <input
                type="file"
                accept="image/*"
                className="hidden"
                onChange={handleAvatarUpload}
              />
            </label>
          </div>

          {/* Form */}
          <Form {...form}>
            <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6">
              <FormField
                control={form.control}
                name="username"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Username</FormLabel>
                    <FormControl>
                      <Input {...field} disabled />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <FormField
                  control={form.control}
                  name="first_name"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>First Name</FormLabel>
                      <FormControl>
                        <Input {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="last_name"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Last Name</FormLabel>
                      <FormControl>
                        <Input {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              <FormField
                control={form.control}
                name="email"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Email Address</FormLabel>
                    <FormControl>
                      <Input {...field} type="email" />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="bio"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Bio</FormLabel>
                    <FormControl>
                      <Textarea
                        rows={4}
                        {...field}
                        placeholder="Write something about yourself..."
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
              {/* Actions */}
              <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-6 border-t">
                {/* Secondary action */}
                <a
                  href="/auth/change-password/"
                  className="text-sm font-medium text-indigo-600 hover:text-indigo-700 hover:underline">
                  Change Password
                </a>

                {/* Primary action */}

                <Button type="submit" size="lg" disabled={form.formState.isSubmitting}>
                  {form.formState.isSubmitting ? 'Saving...' : 'Save Changes'}
                </Button>
              </div>
            </form>
          </Form>
        </CardContent>
      </Card>
    </div>
  );
};

export default ProfilePage;
