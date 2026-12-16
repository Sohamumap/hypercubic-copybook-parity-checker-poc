"""Compare legacy mainframe output with the output of a modernised system, field by field."""
from decimal import Decimal
from copybook import decode, record_length

def compare(legacy_bytes, modern_rows, fields, key, tolerance=Decimal("0")):
    """legacy_bytes: the fixed-width file from the mainframe job.
    modern_rows: list of dicts produced by the new (Java/Python/cloud) job.
    Returns a report dict with every mismatch, keyed by record key."""
    n = record_length(fields)
    legacy = {}
    for i in range(0, len(legacy_bytes), n):
        rec = decode(legacy_bytes[i:i + n], fields)
        legacy[rec[key]] = rec
    modern = {str(r[key]): r for r in modern_rows}
    report = {"records_legacy": len(legacy), "records_modern": len(modern),
              "missing_in_modern": sorted(set(legacy) - set(modern)),
              "extra_in_modern": sorted(set(modern) - set(legacy)),
              "mismatches": []}
    for k in sorted(set(legacy) & set(modern)):
        for f in fields:
            a, b = legacy[k][f.name], modern[k].get(f.name)
            if f.kind == "X":
                ok = str(a) == str(b or "").rstrip()
            else:
                av = a if isinstance(a, list) else [a]
                bv = b if isinstance(b, list) else [b]
                ok = len(av) == len(bv) and all(abs(Decimal(str(x)) - Decimal(str(y))) <= tolerance
                                                for x, y in zip(av, bv))
            if not ok:
                report["mismatches"].append({"key": k, "field": f.name, "legacy": str(a), "modern": str(b)})
    report["parity"] = not (report["missing_in_modern"] or report["extra_in_modern"] or report["mismatches"])
    return report
