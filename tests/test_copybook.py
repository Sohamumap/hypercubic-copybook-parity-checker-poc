from decimal import Decimal
from copybook import parse_copybook, decode, encode, record_length, Field, encode_comp3
from parity import compare

CPY = open("data/ACCTREC.cpy").read()

def test_parse_lengths():
    f = parse_copybook(CPY)
    names = [x.name for x in f]
    assert names[0] == "ACCT-ID" and "MONTHLY-FEE" in names
    bal = f[names.index("BALANCE")]
    assert (bal.kind, bal.digits, bal.scale, bal.length) == ("COMP3", 11, 2, 6)
    assert record_length(f) == 8 + 20 + 4 + 6 + 5 + 9 + 3 * 3

def test_comp3_known_bytes():
    f = Field("X", "COMP3", 5, 2, True)
    assert encode_comp3(Decimal("123.45"), f) == bytes([0x12, 0x34, 0x5C])
    assert encode_comp3(Decimal("-1.00"), f) == bytes([0x00, 0x10, 0x0D])

def test_round_trip_signed_values():
    f = parse_copybook(CPY)
    row = {"ACCT-ID": "Z1", "CUST-NAME": "T", "BRANCH-CODE": 1, "BALANCE": Decimal("-5.55"),
           "INT-RATE": Decimal("0.1234"), "LAST-TXN-AMT": Decimal("-0.01"), "MONTHLY-FEE": [Decimal("1.11")] * 3}
    rec = decode(encode(row, f), f)
    assert rec["BALANCE"] == Decimal("-5.55") and rec["LAST-TXN-AMT"] == Decimal("-0.01")
    assert rec["INT-RATE"] == Decimal("0.1234") and rec["MONTHLY-FEE"] == [Decimal("1.11")] * 3

def test_wrong_length_rejected():
    f = parse_copybook(CPY)
    try:
        decode(b"x" * 10, f)
        assert False
    except ValueError:
        pass

def test_parity_finds_drift_and_missing():
    f = parse_copybook(CPY)
    row = {"ACCT-ID": "K1", "CUST-NAME": "A", "BRANCH-CODE": 1, "BALANCE": Decimal("10.00"),
           "INT-RATE": Decimal("0"), "LAST-TXN-AMT": Decimal("0"), "MONTHLY-FEE": [Decimal("0")] * 3}
    row2 = dict(row, **{"ACCT-ID": "K2"})
    legacy = encode(row, f) + encode(row2, f)
    rep = compare(legacy, [dict(row, BALANCE=Decimal("10.01"))], f, key="ACCT-ID")
    assert not rep["parity"] and rep["missing_in_modern"] == ["K2"]
    assert rep["mismatches"][0]["field"] == "BALANCE"
    ok = compare(legacy, [row, row2], f, key="ACCT-ID")
    assert ok["parity"]
