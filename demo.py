"""Demo: decode a mock EBCDIC file and check a 'modernised' job against it."""
from decimal import Decimal
from copybook import parse_copybook, encode, record_length
from parity import compare

fields = parse_copybook(open("data/ACCTREC.cpy").read())
print(f"Copybook: {len(fields)} fields, record length {record_length(fields)} bytes")

rows = [
    {"ACCT-ID": "A0000001", "CUST-NAME": "JANE SAMPLE", "BRANCH-CODE": 12, "BALANCE": Decimal("15234.50"),
     "INT-RATE": Decimal("0.0325"), "LAST-TXN-AMT": Decimal("-120.75"), "MONTHLY-FEE": [Decimal("5.00")] * 3},
    {"ACCT-ID": "A0000002", "CUST-NAME": "JOHN EXAMPLE", "BRANCH-CODE": 7, "BALANCE": Decimal("-89.10"),
     "INT-RATE": Decimal("0.0150"), "LAST-TXN-AMT": Decimal("2000.00"), "MONTHLY-FEE": [Decimal("0"), Decimal("2.50"), Decimal("2.50")]},
    {"ACCT-ID": "A0000003", "CUST-NAME": "ACME TEST LTD", "BRANCH-CODE": 12, "BALANCE": Decimal("990000.01"),
     "INT-RATE": Decimal("0.0400"), "LAST-TXN-AMT": Decimal("0.00"), "MONTHLY-FEE": [Decimal("9.99")] * 3},
]
legacy_file = b"".join(encode(r, fields) for r in rows)   # what the COBOL job wrote (EBCDIC)

# The rewritten job: same logic, but it rounds interest-bearing balances with float math
modern = [dict(r) for r in rows]
modern[2] = dict(rows[2], BALANCE=float(rows[2]["BALANCE"]) - 0.01)   # a classic float-rounding drift
modern[1] = dict(rows[1])
del modern[1]["CUST-NAME"]; modern[1]["CUST-NAME"] = "JOHN EXAMPL"   # truncation bug in new code

report = compare(legacy_file, modern, fields, key="ACCT-ID")
print(f"Legacy records: {report['records_legacy']}, modern records: {report['records_modern']}")
for m in report["mismatches"]:
    print(f"  MISMATCH {m['key']} {m['field']}: legacy={m['legacy']} modern={m['modern']}")
print("PARITY:", "PASS" if report["parity"] else "FAIL")
