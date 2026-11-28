#!/usr/bin/env python3
"""报告模式：对 pristine.bin 中指定 bundle 跑一遍替换逻辑，只列出命中的词条，不改文件。
用法: python3 analyze_hits.py <pristine.bin> <dict.json> <bundle子串,bundle子串,...>
"""
import json
import re
import struct
import sys
from pathlib import Path

import brotli

sys.path.insert(0, str(Path(__file__).parent))
from patch_full import parse_segments, TABLE_START  # noqa: E402

DELIM_RES = [
    ('"', re.compile(r'"((?:\\.|[^"\\])*)"')),
    ("'", re.compile(r"'((?:\\.|[^'\\])*)'")),
    ("`", re.compile(r"`((?:\\.|[^`\\])*)`")),
]


def main():
    bin_path, dict_path = Path(sys.argv[1]), Path(sys.argv[2])
    wants = [s.strip() for s in sys.argv[3].split(",") if s.strip()]
    d = json.loads(dict_path.read_text())
    exact = dict(d["exact"])
    long_pairs = [(en, zh) for en, zh in d["exact"] if len(en) >= 40]
    patterns = []
    for pat, rep, fl in d["patterns"]:
        try:
            patterns.append((pat, re.compile(pat, re.I if fl == "i" else 0), rep))
        except re.error:
            pass

    data = bin_path.read_bytes()
    segs = parse_segments(data)

    def va_to_off(va):
        for vmaddr, _vs, fileoff, filesize in segs:
            if vmaddr <= va < vmaddr + filesize:
                return fileoff + (va - vmaddr)
        return None

    def entry(o):
        if o < 0 or o + 0x20 > len(data):
            return None
        np_, nl_, dp_, dl_ = struct.unpack_from("<QQQQ", data, o)
        if nl_ == 0 or nl_ > 500 or dl_ < 1:
            return None
        noff, doff = va_to_off(np_), va_to_off(dp_)
        if noff is None or doff is None or noff + nl_ > len(data) or doff + dl_ > len(data):
            return None
        try:
            nm = bytes(data[noff:noff + nl_]).decode()
        except Exception:
            return None
        if not nm or not all(32 <= ord(c) < 127 for c in nm):
            return None
        return {"name": nm, "data_off": doff, "data_len": dl_, "entry_off": o}

    entries, bad, p = [], 0, TABLE_START
    while bad < 8:
        e = entry(p)
        if e is None:
            bad += 1
        else:
            bad = 0
            entries.append(e)
        p += 0x20

    for e in entries:
        if not any(w in e["name"] for w in wants):
            continue
        blob = data[e["data_off"]:e["data_off"] + e["data_len"]]
        try:
            text = brotli.decompress(blob).decode("utf-8")
        except Exception:
            continue
        hits = {}
        for delim, rx in DELIM_RES:
            for m in rx.finditer(text):
                c = m.group(1)
                zh = exact.get(c)
                if zh is not None and zh != c:
                    hits[c] = zh
        long_hits = [(en, zh) for en, zh in long_pairs if en in text and en not in hits]
        pat_hits = []
        for pat, rx, rep in patterns:
            ms = rx.findall(text)
            if ms:
                pat_hits.append((pat, rep, len(ms)))
        print(f"\n===== {e['name']}  字面量命中 {len(hits)} / 长句 {len(long_hits)} / 正则 {len(pat_hits)}")
        for en, zh in sorted(hits.items()):
            print(f"  [{en}] -> [{zh}]")
        for en, zh in long_hits:
            print(f"  LONG [{en[:80]}...] -> [{zh[:40]}...]")
        for pat, rep, n in pat_hits:
            print(f"  REGEX x{n} [{pat}] -> [{rep}]")


if __name__ == "__main__":
    main()
