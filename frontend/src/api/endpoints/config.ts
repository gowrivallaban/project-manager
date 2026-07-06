import { api } from "../client";
import type { FrontendConfig } from "../../types";

export async function fetchConfig(): Promise<FrontendConfig> {
  const { data } = await api.get<FrontendConfig>("/config");
  return data;
}
