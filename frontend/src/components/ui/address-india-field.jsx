import { useEffect, useRef, useState } from 'react';
import { Input } from '@/components/ui/input';
import { useDebounce } from '@/hooks/useDebounce';
import { useIndiaAddressSearch } from '@/hooks/useIndiaAddressSearch';

const PINCODE_API = 'https://nominatim.openstreetmap.org/search';

export default function AddressIndiaField({ value = {}, onChange }) {
  const [address, setAddress] = useState(value.address || '');
  const [state, setState] = useState(value.state || '');
  const [pincode, setPincode] = useState(value.pincode || '');

  // const [focused, setFocused] = useState(false);
  // const userTypingRef = useRef(false);

  // 🔥 USE YOUR DEBOUNCE HOOK
  // const debouncedAddress = useDebounce(address, 400);

  // // 🔥 Query ONLY after debounce + typing + focus
  // const { data: results = [] } = useIndiaAddressSearch(
  //   debouncedAddress,
  //   focused && userTypingRef.current
  // );

  // const selectSuggestion = (r) => {
  //   const a = r.address || {};

  //   userTypingRef.current = false;
  //   setAddress(r.display_name || '');
  //   setPincode(a.postcode || '');
  //   setState(a.state || a.state_district || a.city || a.town || a.village || '');
  // };

  /* ---------------- PINCODE → STATE + ADDRESS ---------------- */
  useEffect(() => {
    if (pincode.length !== 6) return;

    fetch(
      `${PINCODE_API}?postalcode=${pincode}&countrycodes=in&format=json&addressdetails=1&limit=1`,
      { headers: { 'User-Agent': 'TenderApp/1.0' } }
    )
      .then((r) => r.json())
      .then((data) => {
        const item = data?.[0];
        if (!item) return;

        const a = item.address || {};

        // userTypingRef.current = false;
        setAddress(item.display_name || '');
        setState(a.state || a.state_district || a.city || a.town || a.village || '');
      });
  }, [pincode]);

  /* ---------------- Sync Back to Form ---------------- */
  useEffect(() => {
    onChange({ address, state, pincode });
  }, [address, state, pincode]);

  return (
    <div className="space-y-3">
      {/* Address */}
      <div className="relative">
        <Input
          value={address}
          placeholder="Address"
          // onFocus={() => setFocused(true)}
          // onBlur={() => setTimeout(() => setFocused(false), 150)}
          onChange={(e) => {
            // userTypingRef.current = true;
            setAddress(e.target.value);
          }}
        />

        {/* Dropdown ONLY when user types */}
        {/* {focused && userTypingRef.current && results.length > 0 && (
          <div className="absolute z-50 mt-1 w-full rounded-md border bg-white shadow">
            {results.map((r) => (
              <div
                key={r.place_id}
                onMouseDown={(e) => {
                  e.preventDefault(); // 🔥 prevents blur
                  selectSuggestion(r);
                }}
                className="cursor-pointer px-3 py-2 text-sm hover:bg-muted">
                {r.display_name}
              </div>
            ))}
          </div>
        )} */}
      </div>

      {/* State */}
      <Input value={state} placeholder="State" onChange={(e) => setState(e.target.value)} />

      {/* Pincode */}
      <Input
        value={pincode}
        placeholder="Pincode"
        onChange={(e) => setPincode(e.target.value.replace(/\D/g, '').slice(0, 6))}
      />
    </div>
  );
}
