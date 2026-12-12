import { storyFetchJson } from "@/lib/api/story";
import type { IsoDate, SupplierPageOut } from "@/lib/story/types";

export type SupplierChoice = "added" | "something_wrong";

export interface SupplierResponseIn {
  choice: SupplierChoice;
  note?: string;
}

export interface SupplierResponseOut {
  caseId: string;
  recordedOn: IsoDate;
  simulated: boolean;
}

export function fetchSupplierPage(token: string): Promise<SupplierPageOut> {
  return storyFetchJson<SupplierPageOut>(`/api/supplier-responses/${encodeURIComponent(token)}`);
}

export function submitSupplierResponse(token: string, body: SupplierResponseIn): Promise<SupplierResponseOut> {
  const trimmed = body.note?.trim();
  const payload: SupplierResponseIn = trimmed ? { choice: body.choice, note: trimmed } : { choice: body.choice };
  return storyFetchJson<SupplierResponseOut>(`/api/supplier-responses/${encodeURIComponent(token)}`, undefined, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
