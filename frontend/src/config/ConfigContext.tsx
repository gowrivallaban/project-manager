import { createContext, useContext, type ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import { Alert, Spin } from "antd";
import { fetchConfig } from "../api/endpoints/config";
import type { FrontendConfig } from "../types";

const ConfigContext = createContext<FrontendConfig | null>(null);

/** Fetches the YAML-driven frontend config once per session (after login). */
export function ConfigProvider({ children }: { children: ReactNode }) {
  const { data, isLoading, error } = useQuery({
    queryKey: ["config"],
    queryFn: fetchConfig,
    staleTime: Infinity,
  });

  if (isLoading) {
    return (
      <div style={{ display: "flex", justifyContent: "center", paddingTop: 120 }}>
        <Spin size="large" />
      </div>
    );
  }
  if (error || !data) {
    return (
      <Alert
        style={{ margin: 48 }}
        type="error"
        message="Failed to load portal configuration"
        description="The backend /api/config endpoint is unavailable. Check the server logs."
      />
    );
  }
  return <ConfigContext.Provider value={data}>{children}</ConfigContext.Provider>;
}

export function useConfig(): FrontendConfig {
  const ctx = useContext(ConfigContext);
  if (!ctx) throw new Error("useConfig must be used inside <ConfigProvider>");
  return ctx;
}
