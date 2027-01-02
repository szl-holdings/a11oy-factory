import type { DecisionStatus } from "./types.ts";
import type { OrganReceipt } from "./organs.ts";

/** DENIED is a completed fail-closed verdict, not HTTP success. Receipt stays in the body. */
export function organReceiptHttpStatus(status: DecisionStatus): 200 | 403 {
  return status === "DENIED" ? 403 : 200;
}

function isOrganReceipt(value: unknown): value is OrganReceipt {
  return Boolean(value && typeof value === "object" && (value as OrganReceipt).schema === "szl.organ-run/v1");
}

/** Accept a hashed organ receipt, including DENIED verdicts returned as HTTP 403. */
export function readOrganApiReceipt(id: string, httpStatus: number, ok: boolean, body: unknown): OrganReceipt {
  if (isOrganReceipt(body) && body.status === "DENIED") return body;
  if (!ok) {
    const detail =
      typeof body === "string"
        ? body
        : body && typeof body === "object" && "error" in body
          ? String((body as { error: unknown }).error)
          : "";
    throw new Error(detail || `organ ${id} failed (${httpStatus})`);
  }
  if (!isOrganReceipt(body)) throw new Error("organ API did not return a receipt");
  return body;
}
