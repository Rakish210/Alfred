#!/usr/bin/env python3
"""Audit Python scripts: size, mtime, compile status, docstring, imports, exec bit.

Usage: python3 audit_scripts.py <dir> [<dir> ...]
Prints one block per .py file plus a trailing third-party summary.
"""
import ast
import os
import py_compile
import sys
import tempfile

STDLIB = {
    "argparse", "asyncio", "base64", "bisect", "bz2", "calendar", "collections",
    "contextlib", "copy", "csv", "dataclasses", "datetime", "decimal", "difflib",
    "enum", "email", "fnmatch", "fractions", "functools", "getpass", "glob",
    "gzip", "hashlib", "hmac", "html", "http", "inspect", "io", "itertools",
    "json", "logging", "lzma", "math", "mimetypes", "multiprocessing", "os",
    "pathlib", "pickle", "platform", "random", "re", "secrets", "shutil",
    "signal", "socket", "sqlite3", "ssl", "stat", "statistics", "string",
    "struct", "subprocess", "sys", "tarfile", "tempfile", "textwrap", "threading",
    "time", "traceback", "typing", "unicodedata", "urllib", "uuid", "warnings",
    "xml", "zipfile", "zoneinfo",
}


def audit(path):
    src = open(path, encoding="utf-8", errors="replace").read()
    doc = ""
    try:
        tree = ast.parse(src)
        doc = (ast.get_docstring(tree) or "").splitlines()
        doc = doc[0][:100] if doc else ""
    except SyntaxError as e:
        return {"compile": f"FAIL: {e.msg} (line {e.lineno})", "doc": "", "imports": []}

    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            imports.add(node.module.split(".")[0])

    try:
        fd, tmp = tempfile.mkstemp(suffix=".pyc")
        os.close(fd)
        py_compile.compile(path, doraise=True, cfile=tmp)
        os.unlink(tmp)
        compile_status = "OK"
    except Exception as e:
        compile_status = f"FAIL: {type(e).__name__}: {str(e)[:80]}"

    third = sorted(i for i in imports if i not in STDLIB)
    return {"compile": compile_status, "doc": doc, "imports": third}


def main():
    dirs = sys.argv[1:] or ["/opt/data/Alfredx/scripts"]
    total = 0
    for d in dirs:
        if not os.path.isdir(d):
            print(f"(missing dir: {d})")
            continue
        files = sorted(f for f in os.listdir(d) if f.endswith(".py"))
        print(f"\n=== {d} ({len(files)} script(s)) ===")
        for f in files:
            p = os.path.join(d, f)
            st = os.stat(p)
            info = audit(p)
            size = st.st_size
            mtime = __import__("time").strftime("%Y-%m-%d %H:%M", __import__("time").localtime(st.st_mtime))
            print(f"{f}  {size}B  {mtime}  exec={os.access(p, os.X_OK)}")
            print(f"    compile: {info['compile']}")
            print(f"    doc: {info['doc'] or '(none)'}")
            print(f"    third-party: {', '.join(info['imports']) or '(stdlib only)'}")
            total += 1
    print(f"\nTotal: {total} script(s)")


if __name__ == "__main__":
    main()
