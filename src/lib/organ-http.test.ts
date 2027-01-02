import assert from "node:assert/strict";
import test from "node:test";
import { organReceiptHttpStatus, readOrganApiReceipt } from "./organ-http.ts";
import type { OrganReceipt } from "./organs.ts";

function deniedReceipt(overrides: Partial<OrganReceipt> = {}): OrganReceipt {
  return {
    schema: "szl.organ-run/v1",
    id: "N1",
    title: "Serve",
    status: "DENIED",
    honesty: "LIVE",
    evidence_class: "SIMULATED",
    formula_grants_authority: false,
    input: { prompt: "" },
    output: { reason: "empty prompt" },
    limitations: ["Serve refuses empty input"],
    hash: "a".repeat(64),
    created_at: "2026-01-02T00:00:00.000Z",
    ...overrides,
  };
}

test("DENIED organ receipts map to HTTP 403; other verdicts stay 200", () => {
  assert.equal(organReceiptHttpStatus("DENIED"), 403);
  assert.equal(organReceiptHttpStatus("EXECUTED"), 200);
  assert.equal(organReceiptHttpStatus("APPROVED"), 200);
  assert.equal(organReceiptHttpStatus("AWAITING_APPROVAL"), 200);
});

test("FE accepts a DENIED receipt on HTTP 403 and keeps the verdict", () => {
  const receipt = deniedReceipt();
  const accepted = readOrganApiReceipt("N1", 403, false, receipt);
  assert.equal(accepted.status, "DENIED");
  assert.equal(accepted.hash, receipt.hash);
});

test("FE still accepts a DENIED receipt if an older 200 response is seen", () => {
  const receipt = deniedReceipt();
  assert.equal(readOrganApiReceipt("N1", 200, true, receipt).status, "DENIED");
});

test("FE does not treat a non-receipt 403 as DENIED success", () => {
  assert.throws(() => readOrganApiReceipt("N1", 403, false, { error: "forbidden" }), /forbidden/);
});

test("FE still requires a receipt schema on HTTP 200", () => {
  assert.throws(() => readOrganApiReceipt("N1", 200, true, { ok: true }), /did not return a receipt/);
});

test("EXECUTED receipts on HTTP 200 remain readable", () => {
  const receipt = deniedReceipt({ status: "EXECUTED", output: { gpu: false } });
  assert.equal(readOrganApiReceipt("N1", 200, true, receipt).status, "EXECUTED");
});
