#!/usr/bin/env python3
"""
盘点未汉化文案：从 pristine 主程序提取全部字符串字面量，
减去词典已覆盖 / 正则已覆盖 / 已是中文的，输出疑似 UI 文案候选。

用法: python3 mine_untranslated.py <pristine.bin> [词典 json] [输出 json]
候选带出现次数与上下文片段，供人工判断是否为界面文案
（单字 Title-case 词可能是内部标识符，如 "Home"，必须看上下文）。
"""
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

import brotli

sys.path.insert(0, str(Path(__file__).parent))
from patch_full import DELIM_RES, TABLE_START, TEXT_EXTS, parse_segments

BAD_CHARS = set('{}<>_=\\#@[]|~^*$`\n\t')
CODE_HINTS = ("http", "www.", ".js", ".json", ".png", ".svg", ".css",
              "function", "return ", "=>", "console.", "process.")


def ui_likely(s):
    if not (3 <= len(s) <= 160):
        return False
    if any(c in BAD_CHARS for c in s):
        return False
    if any(h in s for h in CODE_HINTS):
        return False
    if s.startswith("/") or s.endswith("/"):
        return False
    if re.search(r"[\u4e00-\u9fff]", s):
        return False
    if not re.search(r"[A-Za-z]", s):
        return False
    # 至少像一句文案：含空格 / 以冒号句号结尾 / 单个实词
    if " " in s or s.endswith(":") or s.endswith("."):
        return True
    return bool(re.fullmatch(r"[A-Za-z][a-z]+", s)) or bool(
        re.fullmatch(r"[A-Z][a-z]+", s))


def main():
    bin_path = Path(sys.argv[1])
    dict_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).with_name("dict_merged.json")
    out_path = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(__file__).with_name("untranslated_candidates.json")
    d = json.loads(dict_path.read_text())
    exact = {en for en, _ in d["exact"]}
    patterns = []
    for pat, _rep, fl in d["patterns"]:
        try:
            patterns.append(re.compile(pat, re.I if fl == "i" else 0))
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

    def count_valid_run(start, limit=40):
        cnt, bad, pp = 0, 0, start
        while bad < 8 and cnt < limit:
            if entry(pp) is None:
                bad += 1
            else:
                bad = 0
                cnt += 1
            pp += 0x20
        return cnt

    table_start = TABLE_START if count_valid_run(TABLE_START) >= 30 else None
    if table_start is None:
        print("错误: 已知偏移定位失败（本脚本只处理 v1.5.0 布局）")
        sys.exit(3)
    entries, bad_streak, p = [], 0, table_start
    while bad_streak < 8:
        e = entry(p)
        if e is None:
            bad_streak += 1
        else:
            bad_streak = 0
            entries.append(e)
        p += 0x20
    targets = [e for e in entries if e["name"].endswith(TEXT_EXTS)]
    print(f"文本资源 {len(targets)} 个，开始提取字面量…", flush=True)

    counts = Counter()
    bundles = defaultdict(set)
    contexts = {}
    total_literals = 0
    for idx, e in enumerate(targets):
        if idx % 100 == 0:
            print(f"  进度 {idx}/{len(targets)}", flush=True)
        blob = bytes(data[e["data_off"]:e["data_off"] + e["data_len"]])
        try:
            text = brotli.decompress(blob).decode("utf-8")
        except Exception:
            continue
        for _delim, rx in DELIM_RES:
            for m in rx.finditer(text):
                s = m.group(1)
                total_literals += 1
                counts[s] += 1
                if len(bundles[s]) < 3:
                    bundles[s].add(e["name"].split("/")[-1])
                if s not in contexts:
                    a = max(0, m.start() - 45)
                    b = min(len(text), m.end() + 45)
                    contexts[s] = re.sub(r"\s+", " ", text[a:b])

    print(f"字面量总出现 {total_literals:,}，去重 {len(counts):,}")
    cands = []
    covered = 0
    for s, c in counts.items():
        if s in exact or any(rx.search(s) for rx in patterns):
            covered += 1
            continue
        if ui_likely(s):
            cands.append({"en": s, "count": c,
                          "bundles": sorted(bundles[s]),
                          "context": contexts.get(s, "")})
    cands.sort(key=lambda x: -x["count"])
    print(f"词典/正则已覆盖去重字面量 {covered:,}；UI 候选 {len(cands):,} 条")
    out_path.write_text(json.dumps(cands, ensure_ascii=False, indent=1))
    print(f"候选已写入 {out_path}（按出现次数排序）")


if __name__ == "__main__":
    main()
