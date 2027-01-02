"""Organ POST must not report DENIED as HTTP success."""

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class OrganDeniedHttpContractTests(unittest.TestCase):
    def test_route_maps_denied_off_http_200(self):
        route = (ROOT / "src/routes/api/a11oy/v1/organs.$id.ts").read_text(encoding="utf-8")
        self.assertNotIn('receipt.status === "DENIED" ? 200 : 200', route)
        self.assertIn("organReceiptHttpStatus(receipt.status)", route)
        helper = (ROOT / "src/lib/organ-http.ts").read_text(encoding="utf-8")
        self.assertIn('return status === "DENIED" ? 403 : 200;', helper)

    def test_frontend_reads_denied_receipts_from_non_2xx(self):
        ledger = (ROOT / "src/lib/organ-ledger.ts").read_text(encoding="utf-8")
        helper = (ROOT / "src/lib/organ-http.ts").read_text(encoding="utf-8")
        workbench = (ROOT / "src/components/organ-workbench.tsx").read_text(encoding="utf-8")
        self.assertIn("readOrganApiReceipt", ledger)
        self.assertIn('body.status === "DENIED"', helper)
        self.assertIn('receipt.status === "DENIED"', workbench)
        self.assertIn("DENIED", workbench)


if __name__ == "__main__":
    unittest.main()
