import { snakeToPascalCase } from '@/utils/utils';
import { Badge } from '../ui/badge';

export function StatusBadge({ status }) {
  const map = {
    draft: 'bg-gray-100 text-gray-700 border-gray-200',
    in_progress: 'bg-blue-100 text-blue-700 border-blue-200',
    submitted: 'bg-green-100 text-green-700 border-green-200',
    rejected: 'bg-red-100 text-red-700 border-red-200'
  };

  return (
    <Badge
      variant="secondary"
      className={`px-2.5 py-1 rounded-full border text-xs whitespace-nowrap font-medium ${
        map[status] || map['draft']
      }`}>
      {snakeToPascalCase(status)}
    </Badge>
  );
}
