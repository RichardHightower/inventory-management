#!/usr/bin/env python3
"""Inventory Vue single-file components and flag performance and reuse signals.

Usage: python3 scan.py [client/src] [--json]
Read-only. Stdlib only. Regex heuristics, so every hit is a lead to confirm by reading the code.
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

LARGE_SFC = 400  # ponytail: fixed line threshold; make it a flag if teams disagree

CHECKS = {
    # v-for keyed by the loop index, or with no :key at all
    "vfor_index_key": re.compile(r'v-for="\(?\s*\w+\s*,\s*(\w+)\s*\)?\s+in[^"]*"[^>]*:key="\1"'),
    "vfor_no_key": re.compile(r'<[^>]*v-for="[^"]*"(?![^>]*:key)[^>]*>'),
    # v-if on the same element as v-for (Vue 3 evaluates v-if first)
    "vif_with_vfor": re.compile(r'<[^>]*v-for="[^"]*"[^>]*v-if=|<[^>]*v-if="[^"]*"[^>]*v-for='),
    # method or filter call inside a template interpolation, run on every render
    "call_in_template": re.compile(r"\{\{[^}]*\b\w+\([^)]*\)[^}]*\}\}"),
    "deep_watch": re.compile(r"deep\s*:\s*true"),
    "inline_style": re.compile(r'\sstyle="'),
    "direct_axios": re.compile(r"\baxios\.(get|post|put|patch|delete)\("),
    "hardcoded_api_url": re.compile(r"https?://localhost:\d+"),
    "console_log": re.compile(r"console\.log\("),
}

FUNC_NAME = re.compile(r"(?:const\s+(\w+)\s*=\s*(?:async\s*)?\(|function\s+(\w+)\s*\()")


def block(src, tag):
    m = re.search(rf"<{tag}[^>]*>(.*)</{tag}>", src, re.S)
    return m.group(1) if m else ""


def scan_file(path, root):
    src = path.read_text(encoding="utf-8")
    template, script, style = block(src, "template"), block(src, "script"), block(src, "style")
    hits = {}
    for name, rx in CHECKS.items():
        where = template if name in {"vfor_index_key", "vfor_no_key", "vif_with_vfor",
                                     "call_in_template", "inline_style"} else script
        offset = src.find(where) if where else 0
        found = rx.finditer(where)
        if name == "call_in_template":
            # ponytail: i18n t('key') calls are cheap lookups; drop them so real per-render work shows
            found = [m for m in found if re.search(r"\b(?!t\()\w+\(", re.sub(r"\$?\bt\([^)]*\)", "", m.group(0)))]
        lines = sorted({src.count("\n", 0, offset + m.start()) + 1 for m in found})
        if lines:
            hits[name] = lines
    names = [a or b for a, b in FUNC_NAME.findall(script)]
    return {
        "file": str(path.relative_to(root)),
        "lines": src.count("\n") + 1,
        "template_lines": template.count("\n"),
        "script_lines": script.count("\n"),
        "style_lines": style.count("\n"),
        "scoped_style": bool(re.search(r"<style[^>]*scoped", src)),
        "refs": len(re.findall(r"\bref\(", script)),
        "computed": len(re.findall(r"\bcomputed\(", script)),
        "watchers": len(re.findall(r"\bwatch(?:Effect)?\(", script)),
        "components_used": sorted(set(re.findall(r"<([A-Z]\w+)", template))),
        "functions": names,
        "large": src.count("\n") + 1 > LARGE_SFC,
        "hits": hits,
    }


def main(argv):
    root = Path(argv[0] if argv and not argv[0].startswith("--") else "client/src").resolve()
    files = [scan_file(p, root) for p in sorted(root.rglob("*.vue"))]
    by_name = defaultdict(list)
    for f in files:
        for n in f["functions"]:
            by_name[n].append(f["file"])
    shared = set()
    for p in root.rglob("*.js"):
        shared.update(a or b for a, b in FUNC_NAME.findall(p.read_text(encoding="utf-8")))
    dupes = {n: fs for n, fs in by_name.items() if len(fs) > 1}
    report = {
        "root": str(root),
        "components": files,
        "duplicate_functions": dupes,
        "duplicates_of_shared_js": {n: fs for n, fs in by_name.items() if n in shared},
    }
    if "--json" in argv:
        print(json.dumps(report, indent=2))
        return
    print(f"{len(files)} components under {root}\n")
    print(f"{'file':45} {'lines':>5} {'tmpl':>5} {'scr':>5} {'css':>5} {'ref':>4} {'cmp':>4} {'wat':>4}")
    for f in sorted(files, key=lambda f: -f["lines"]):
        flag = " LARGE" if f["large"] else ""
        print(f"{f['file']:45} {f['lines']:5} {f['template_lines']:5} {f['script_lines']:5} "
              f"{f['style_lines']:5} {f['refs']:4} {f['computed']:4} {f['watchers']:4}{flag}")
    print("\nSignals (file: check -> lines)")
    for f in files:
        for name, lines in f["hits"].items():
            print(f"  {f['file']}: {name} -> {lines[:12]}{' ...' if len(lines) > 12 else ''}")
    print("\nFunctions defined in more than one component")
    for n, fs in sorted(dupes.items(), key=lambda kv: -len(kv[1])):
        print(f"  {n}: {len(fs)} -> {', '.join(fs)}")
    print("\nComponent functions with the same name as a shared .js function")
    for n, fs in report["duplicates_of_shared_js"].items():
        print(f"  {n}: {', '.join(fs)}")


def _self_test():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "A.vue"
        p.write_text('<template><li v-for="(x, i) in xs" :key="i">{{ fmt(x) }}</li>'
                     '<p v-for="y in ys">{{ y }}</p></template>\n'
                     '<script>\nconst fmt = (v) => v\nwatch(a, b, { deep: true })\n</script>')
        (Path(d) / "B.vue").write_text("<template><b/></template><script>\nconst fmt = (v) => v\n</script>")
        r = scan_file(p, Path(d))
        assert "vfor_index_key" in r["hits"], r
        assert "vfor_no_key" in r["hits"], r
        assert "call_in_template" in r["hits"], r
        q = Path(d) / "C.vue"
        q.write_text("<template><p>{{ t('a.b') }}</p></template><script></script>")
        assert "call_in_template" not in scan_file(q, Path(d))["hits"]
        assert "deep_watch" in r["hits"], r
        assert r["functions"] == ["fmt"], r
    print("self-test ok")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        _self_test()
    else:
        main(sys.argv[1:])
