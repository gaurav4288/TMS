import { useQuery } from '@tanstack/react-query';

const NOMINATIM = 'https://nominatim.openstreetmap.org/search';

export function useIndiaAddressSearch(query, enabled) {
  return useQuery({
    queryKey: ['india-address', query],
    enabled: enabled && query.length >= 3,
    queryFn: async () => {
      const res = await fetch(
        `${NOMINATIM}?q=${query}&countrycodes=in&format=json&addressdetails=1&limit=5`,
        { headers: { 'User-Agent': 'TenderApp/1.0' } }
      );
      const data = await res.json();
      return data.filter((i) => i.address?.country_code === 'in');
    },
    staleTime: 1000 * 60 * 5,
    refetchOnWindowFocus: false
  });
}
