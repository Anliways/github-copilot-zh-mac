#!/usr/bin/env python3
"""
Copilot macOS 汉化 · 全量补丁（对应用副本主程序运行）

方法（与 Windows 二进制汉化工具同路线，并针对 JS 安全性做了收敛）：
1. 全量枚举 Tauri 资源表（663 条）
2. 对每个可 brotli 解压的文本资源（.js/.json/.html）：
   a. 引号感知扫描字符串字面量，只替换「整个字面量内容 == 词典英文」的，
      保留原引号 — 避免误伤代码标识符
   b. 长度 ≥40 的长条目再做全文兜底替换（这类串足够独特，不会撞代码）
   c. 应用正则规则（动态文案，如 “X 分钟前”）
3. 降质重压缩塞回原长度、零填充、更新资源表 data_len
4. 回读抽查校验

用法: python3 patch_full.py <副本主程序路径> [词典 json]
报告: 同目录 full_report.json
"""
import json
import os
import re
import struct
import sys
from pathlib import Path

import brotli

TABLE_START = 576990112
TEXT_EXTS = (".js", ".json", ".html")

DELIM_RES = [
    ('"', re.compile(r'"((?:\\.|[^"\\])*)"')),
    ("'", re.compile(r"'((?:\\.|[^'\\])*)'")),
    ("`", re.compile(r"`((?:\\.|[^`\\])*)`")),
]


def parse_segments(data):
    ncmds = struct.unpack_from("<I", data, 16)[0]
    segs, off = [], 32
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from("<II", data, off)
        if cmd == 0x19:
            vmaddr, vmsize, fileoff, filesize = struct.unpack_from("<QQQQ", data, off + 24)
            segs.append((vmaddr, vmsize, fileoff, filesize))
        off += cmdsize
    return segs


def main():
    bin_path = Path(sys.argv[1])
    dict_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).with_name("dict_merged.json")
    d = json.loads(dict_path.read_text())
    # PATCH_DENY=词条,词条：这些英文原样保留不译（有些字面量是程序内部标识符，
    # 如键盘键名 "Home"，翻了会让应用崩溃；见 denylist 说明）
    deny = {s for s in os.environ.get("PATCH_DENY", "").split(",") if s}
    if deny:
        print(f"PATCH_DENY 生效: {sorted(deny)}")
    exact = {en: zh for en, zh in d["exact"] if en not in deny}
    long_pairs = [(en, zh) for en, zh in d["exact"] if len(en) >= 40 and en not in deny]
    patterns = []
    for pat, rep, fl in d["patterns"]:
        try:
            patterns.append((re.compile(pat, re.I if fl == "i" else 0), rep))
        except re.error:
            pass
    print(f"词典: 精确 {len(exact)} 条（长条目兜底 {len(long_pairs)}），正则 {len(patterns)} 条")

    data = bytearray(bin_path.read_bytes())
    print(f"目标: {bin_path}  大小 {len(data):,}")
    segs = parse_segments(bytes(data))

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

    # 资源表定位：先试已知偏移（v1.5.0），失败则用 /assets/ 名称指针反查
    # （官方版本更新后表偏移会变，插件 watcher 重打时靠这一步自适应）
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

    table_start = None
    if count_valid_run(TABLE_START) >= 30:
        table_start = TABLE_START
    else:
        raw = bytes(data)
        cands = []
        idx = 0
        while True:
            i = raw.find(b"/assets/", idx)
            if i < 0:
                break
            idx = i + 1
            va = None
            for vmaddr, _vs, fileoff, filesize in segs:
                if fileoff <= i < fileoff + filesize:
                    va = vmaddr + (i - fileoff)
                    break
            if va is None:
                continue
            needle = struct.pack("<Q", va)
            j = 0
            while True:
                h = raw.find(needle, j)
                if h < 0:
                    break
                j = h + 1
                e0 = entry(h)
                if e0 and e0["name"].startswith("/assets/"):
                    cands.append(h)
        for h in sorted(set(cands)):
            if count_valid_run(h) >= 30:
                table_start = h
                break
    if table_start is None:
        print("错误: 无法定位资源表（应用版本可能已大改）")
        sys.exit(3)
    print(f"资源表定位: {table_start}")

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
    print(f"资源表: {len(entries)} 条，文本资源 {len(targets)} 个")

    # 调试/安全过滤：PATCH_SKIP=子串,子串（命中的 bundle 不打补丁）
    skip_subs = [s for s in os.environ.get("PATCH_SKIP", "").split(",") if s]
    if skip_subs:
        print(f"PATCH_SKIP 生效: {skip_subs}")

    total_repl = 0
    per_bundle = []
    skipped = []
    for idx, e in enumerate(targets):
        if skip_subs and any(s in e["name"] for s in skip_subs):
            continue
        if idx % 50 == 0:
            print(f"  进度 {idx}/{len(targets)}", flush=True)
        blob = bytes(data[e["data_off"]:e["data_off"] + e["data_len"]])
        try:
            text = brotli.decompress(blob).decode("utf-8")
        except Exception:
            continue
        orig_len = e["data_len"]
        orig_text = text

        def build(drop):
            # a. 引号定界替换 + b. 长条目兜底 + c. 正则；drop 中的词条保持英文
            t = orig_text
            cnt = 0
            applied = {}
            for delim, rx in DELIM_RES:
                def cb(m, delim=delim):
                    c = m.group(1)
                    zh = exact.get(c)
                    if zh is not None and zh != c and c not in drop:
                        cb.n += 1
                        applied[c] = zh
                        return delim + zh + delim
                    return m.group(0)
                cb.n = 0
                t = rx.sub(cb, t)
                cnt += cb.n
            for en, zh in long_pairs:
                if en in drop:
                    continue
                c = t.count(en)
                if c:
                    t = t.replace(en, zh)
                    applied[en] = zh
                    cnt += c
            for rx, rep in patterns:
                t, c = rx.subn(rep, t)
                cnt += c
            return t, cnt, applied

        def try_fit(t):
            nb = t.encode("utf-8")
            for q in range(11, 0, -1):
                c = brotli.compress(nb, quality=q)
                if len(c) <= orig_len:
                    return c
            for w in (24, 22, 20, 18, 16, 14, 12, 10):
                for q in (11, 9):
                    try:
                        c = brotli.compress(nb, quality=q, lgwin=w)
                    except Exception:
                        continue
                    if len(c) <= orig_len:
                        return c
            return None

        text, n, applied = build(set())
        if not n:
            continue
        comp = try_fit(text)
        if comp is None and applied:
            # 逐个丢弃体积增长最大的词条，直到塞得下（最多丢 15 条，其余保留中文）
            growth = sorted(
                applied.items(),
                key=lambda kv: -(len(kv[1].encode("utf-8")) - len(kv[0].encode("utf-8"))))
            drop = set()
            for en, _zh in growth[:15]:
                drop.add(en)
                text, n, _a = build(drop)
                comp = try_fit(text)
                if comp is not None:
                    print(f"  丢条塞回: {e['name']} 丢弃 {len(drop)} 条后成功（保留 {n} 处）")
                    break
        if comp is None:
            skipped.append(e["name"])
            print(f"  跳过(压不回): {e['name']}  本应替换 {n} 处")
            continue
        used_q = None
        off = e["data_off"]
        data[off:off + orig_len] = comp + b"\x00" * (orig_len - len(comp))
        struct.pack_into("<Q", data, e["entry_off"] + 0x18, len(comp))
        total_repl += n
        per_bundle.append({"bundle": e["name"], "replacements": n,
                           "orig_len": orig_len, "new_len": len(comp), "quality": used_q})

    bin_path.write_bytes(bytes(data))
    per_bundle.sort(key=lambda x: -x["replacements"])
    print(f"\n完成: {len(per_bundle)} 个资源共替换 {total_repl} 处；跳过 {len(skipped)} 个")
    for b in per_bundle[:15]:
        print(f"  {b['replacements']:5d} 处  {b['bundle']}")

    # 回读抽查
    data2 = bin_path.read_bytes()
    checks = {}
    probes = ["No sessions yet", "暂无会话", "Toggle sidebar", "切换侧边栏",
              "Settings", "设置", "New session", "新建会话"]
    found = {pr: 0 for pr in probes}
    for e in targets:
        dl = struct.unpack_from("<Q", data2, e["entry_off"] + 0x18)[0]
        try:
            t = brotli.decompress(data2[e["data_off"]:e["data_off"] + dl]).decode("utf-8")
        except Exception:
            continue
        for pr in probes:
            found[pr] += t.count(pr)
    checks = found
    print(f"回读抽查计数: {checks}")

    report = {"total_replacements": total_repl, "bundles_changed": len(per_bundle),
              "skipped_no_fit": skipped, "per_bundle": per_bundle, "probe_counts": checks}
    Path(__file__).with_name("full_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2))
    print("报告: full_report.json")


if __name__ == "__main__":
    main()
