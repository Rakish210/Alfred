#!/usr/bin/env python3
"""Gotenberg (VPS) istemci yardımcı. Çevre değişkenleri: GOTENBERG_URL, GOTENBERG_USERNAME, GOTENBERG_PASSWORD."""
import os, sys, urllib.request, urllib.parse, mimetypes
from pathlib import Path


def _auth_header():
    import base64
    u = os.environ.get("GOTENBERG_USERNAME", "")
    p = os.environ.get("GOTENBERG_PASSWORD", "")
    token = base64.b64encode(f"{u}:{p}".encode()).decode()
    return {"Authorization": f"Basic {token}"}


def _post(endpoint, files, extra=None):
    url = os.environ.get("GOTENBERG_URL", "").rstrip("/") + endpoint
    boundary = "----gotenbergform"
    body = []
    for name, path in files.items():
        p = Path(path)
        ctype = mimetypes.guess_type(str(p))[0] or "application/octet-stream"
        body.append(f"--{boundary}\r\n".encode())
        body.append(f'Content-Disposition: form-data; name="{name}"; filename="{p.name}"\r\n'.encode())
        body.append(f"Content-Type: {ctype}\r\n\r\n".encode())
        body.append(p.read_bytes())
        body.append(b"\r\n")
    if extra:
        for k, v in extra.items():
            body.append(f"--{boundary}\r\n".encode())
            body.append(f'Content-Disposition: form-data; name="{k}"\r\n\r\n'.encode())
            body.append(f"{v}\r\n".encode())
    body.append(f"--{boundary}--\r\n".encode())
    data = b"".join(body)
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    for k, v in _auth_header().items():
        req.add_header(k, v)
    with urllib.request.urlopen(req) as r:
        return r.read()


def html_to_pdf(html_path, out_path):
    return _post("/forms/chromium/convert/html", {"files": html_path}, None)


def office_to_pdf(file_path, out_path):
    return _post("/forms/libreoffice/convert", {"files": file_path}, None)


def main():
    if len(sys.argv) < 4:
        print("Kullanım: gotenberg_convert.py <html|office> <girdi> <çıktı.pdf>")
        sys.exit(1)
    mode, inp, out = sys.argv[1], sys.argv[2], sys.argv[3]
    if mode == "html":
        data = html_to_pdf(inp, out)
    elif mode == "office":
        data = office_to_pdf(inp, out)
    else:
        print("mode: html | office")
        sys.exit(1)
    Path(out).write_bytes(data)
    print(f"OK: {out} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
