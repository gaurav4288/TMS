"use client";
import { useQuery } from "@tanstack/react-query";
import axios from "axios";
import { getCsrfToken } from "./utils";
import { ApiMethodType } from "./types";

export const fetchData = async ({
  url,
  method = "get" as ApiMethodType,
  data,
  headersParms,
  onError, // Accept custom error handler
  ...params
}: {
  url: string;
  method?: ApiMethodType;
  data?: any;
  headersParms?: Record<string, string>;
  onError?: (error: string) => void;
}) => {
  try {
    if (!url) return null;

    const fetchedData = await axios({
      method: method,
      url: url,
      data: data,
      withCredentials: true,
      ...params,
      headers: {
        "X-CSRFToken": getCsrfToken(),
        ...headersParms,
      },
    });

    if (fetchedData.status !== 200 && fetchedData.status !== 201) return null;
    if (fetchedData?.data?.error) throw new Error(fetchedData.data.error);

    return fetchedData?.data;
  } catch (error: any) {
    const errorMessage =
      error?.response?.data?.error || error?.message || "An error occurred";

    if (onError) {
      onError(errorMessage); // Call custom error handler
    }

    throw new Error(errorMessage); // Still throw error for React Query
  }
};

export const useGetData = (
  keyName: string,
  url: string,
  method: ApiMethodType,
  data: any
) => {
  return useQuery({
    queryKey: [keyName],
    queryFn: () => fetchData({ url: url, method: method, data: data }),
  });
};
