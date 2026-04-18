import { z } from 'zod';

export const ProfileSchema = z.object({
    username: z.string().min(3, 'Username must be at least 3 characters'),
    first_name: z.string().optional(),
    last_name: z.string().optional(),
    email: z.string().email('Invalid email format'),
    bio: z.string().max(300, 'Bio cannot exceed 300 chars').optional()
});
