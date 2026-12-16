"""Parse a COBOL copybook and decode fixed-width mainframe records.

Supports the field types most business copybooks use:
  PIC X(n)            alphanumeric (EBCDIC cp037 or ASCII)
  PIC 9(n), S9(n)V99  zoned decimal (sign in the last byte's zone nibble)
  COMP-3              packed decimal (two digits per byte, sign in last nibble)
  OCCURS n TIMES      repeated elementary fields
"""
import re
from dataclasses import dataclass
from decimal import Decimal

@dataclass
class Field:
    name: str
    kind: str        # "X", "ZONED", "COMP3"
    digits: int      # total digits (numeric) or length (X)
    scale: int = 0
    signed: bool = False
    occurs: int = 1

    @property
    def length(self):
        if self.kind == "X":
            return self.digits
        if self.kind == "ZONED":
            return self.digits
        return self.digits // 2 + 1   # COMP-3

def _pic_digits(pic):
    """'S9(5)V99' -> (signed, int_digits, scale)"""
    signed = pic.startswith("S")
    pic = pic.lstrip("S")
    def count(part):
        n = 0
        for m in re.finditer(r"9\((\d+)\)|9", part):
            n += int(m.group(1)) if m.group(1) else 1
        return n
    whole, _, frac = pic.partition("V")
    return signed, count(whole), count(frac)

LINE = re.compile(r"^\s*\d+\s+([A-Z0-9-]+)\s+PIC\s+([^\s.]+)(.*?)\.?\s*$")

def parse_copybook(text):
    fields = []
    for raw in text.splitlines():
        line = raw[6:72] if len(raw) > 6 and raw[:6].strip().isdigit() else raw
        line = line.upper().strip()
        if not line or line.startswith("*"):
            continue
        m = LINE.match(line)
        if not m:
            continue  # group items carry no storage of their own here
        name, pic, rest = m.groups()
        occurs = 1
        om = re.search(r"OCCURS\s+(\d+)", rest)
        if om:
            occurs = int(om.group(1))
        if pic.startswith("X"):
            xm = re.match(r"X\((\d+)\)", pic)
            fields.append(Field(name, "X", int(xm.group(1)) if xm else len(pic), occurs=occurs))
            continue
        signed, whole, scale = _pic_digits(pic)
        kind = "COMP3" if "COMP-3" in rest else "ZONED"
        fields.append(Field(name, kind, whole + scale, scale, signed, occurs))
    return fields

def record_length(fields):
    return sum(f.length * f.occurs for f in fields)

def _zoned(b, f, ebcdic):
    digits = ""
    for i, byte in enumerate(b):
        digits += str(byte & 0x0F)
    sign = 1
    if f.signed:
        zone = b[-1] >> 4
        sign = -1 if zone == 0xD else 1
    if not ebcdic and f.signed and chr(b[-1]) in "pqrstuvwxy":   # ASCII overpunch negative
        digits = digits[:-1] + str("pqrstuvwxy".index(chr(b[-1])))
        sign = -1
    return sign * Decimal(int(digits)).scaleb(-f.scale)

def _comp3(b, f):
    nibbles = []
    for byte in b:
        nibbles += [byte >> 4, byte & 0x0F]
    sign_n = nibbles.pop()
    value = int("".join(str(n) for n in nibbles) or "0")
    sign = -1 if sign_n in (0xB, 0xD) else 1
    return sign * Decimal(value).scaleb(-f.scale)

def decode(record, fields, ebcdic=True):
    if len(record) != record_length(fields):
        raise ValueError(f"record is {len(record)} bytes, copybook expects {record_length(fields)}")
    out, pos = {}, 0
    for f in fields:
        vals = []
        for _ in range(f.occurs):
            chunk = record[pos:pos + f.length]; pos += f.length
            if f.kind == "X":
                vals.append(chunk.decode("cp037" if ebcdic else "ascii").rstrip())
            elif f.kind == "ZONED":
                vals.append(_zoned(chunk, f, ebcdic))
            else:
                vals.append(_comp3(chunk, f))
        out[f.name] = vals if f.occurs > 1 else vals[0]
    return out

# --- encoders, used to build test fixtures and the mock "legacy" file ---
def encode_comp3(value, f):
    q = int(Decimal(value).scaleb(f.scale))
    digits = str(abs(q)).rjust(f.digits, "0")
    nibbles = [int(c) for c in digits] + [0xD if q < 0 else 0xC]
    if len(nibbles) % 2:
        nibbles = [0] + nibbles
    return bytes((nibbles[i] << 4) | nibbles[i + 1] for i in range(0, len(nibbles), 2))

def encode_zoned(value, f):
    q = int(Decimal(value).scaleb(f.scale))
    digits = str(abs(q)).rjust(f.digits, "0")
    b = bytearray(0xF0 | int(c) for c in digits)
    if f.signed:
        b[-1] = (0xD0 if q < 0 else 0xC0) | (b[-1] & 0x0F)
    return bytes(b)

def encode(row, fields):
    out = b""
    for f in fields:
        vals = row[f.name] if f.occurs > 1 else [row[f.name]]
        for v in vals:
            if f.kind == "X":
                out += str(v).ljust(f.length)[:f.length].encode("cp037")
            elif f.kind == "ZONED":
                out += encode_zoned(v, f)
            else:
                out += encode_comp3(v, f)
    return out
