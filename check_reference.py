"""Compare the original Kega Fusion snapshots of Hero attacking Gizmo."""
from pathlib import Path

folder = Path(__file__).resolve().parent / "documents" / "savestates"


def read_state(name):
    data = (folder / (name + " attack.gsx")).read_bytes()
    if len(data) != 140408 or data[:4] != b"GST\0" or not data[0x10C78]:
        raise ValueError(f"Unexpected reference snapshot: {name}")
    return data


before, after = map(read_state, ("avant", "apres"))
for label, offset, width, expected in [
    ("Hero HP", 0x10C86, 2, (12, 12)),
    ("Hero EXP", 0x10CA8, 1, (0, 15)),
    ("Gizmo HP", 0x1149E, 2, (5, 2)),
]:
    values = tuple(int.from_bytes(s[offset:offset + width], "big") for s in (before, after))
    print(f"{label}: {values[0]} -> {values[1]}")
    if values != expected:
        raise SystemExit(f"Unexpected {label}, expected {expected}")
