import { useState, useEffect } from 'react';

export const useStore = (store, selector) => {
  const result = store(selector);
  const [data, setData] = useState(result);

  useEffect(() => {
    setData(result);
  }, [result]);

  return data;
};
