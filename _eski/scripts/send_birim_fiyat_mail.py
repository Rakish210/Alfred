import json, base64, urllib.request, urllib.parse, os, sys

KEY = open("/opt/data/.env").read().split("AGENTMAIL_API_KEY=",1)[1].splitlines()[0].strip()
INBOX = "krc_info@agentmail.to"
FOLDER = "/opt/data/Mekanik Birim Fiyat"

# Recipients: (email, list of attachment types)
RECIPIENTS = [
    ("melih-karaca@hotmail.com", ["pdf", "json"]),
    ("ayhanarslanselfbox@gmail.com", ["pdf"]),
    ("egthakan@hotmail.com", ["pdf"]),
]

def b64(path):
    with open(path,"rb") as f:
        return base64.b64encode(f.read()).decode()

def send_one(to, subject, text, files):
    attachments = [{"filename": os.path.basename(p), "content_type": ct, "content": b64(p)} for p,ct in files]
    payload = {"to":[to], "subject": subject, "text": text, "attachments": attachments}
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        "https://api.agentmail.to/v0/inboxes/%s/messages/send" % urllib.parse.quote(INBOX, safe=""),
        data=data, headers={"Authorization":"Bearer "+KEY, "Content-Type":"application/json"},
    )
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())

def main():
    import datetime
    if len(sys.argv) > 1:
        ym = sys.argv[1]
    else:
        now = datetime.datetime.now()
        ym = "%d-%02d" % (now.year, now.month)
    y, m = ym.split("-")
    months = {"01":"Ocak","02":"Subat","03":"Mart","04":"Nisan","05":"Mayis","06":"Haziran","07":"Temmuz","08":"Agustos","09":"Eylul","10":"Ekim","11":"Kasim","12":"Aralik"}
    ayname = months[m]
    pdf = os.path.join(FOLDER, "%s-%s-Mekanik-Birim-Fiyat-Listesi.pdf" % (y, ayname))
    jsn = os.path.join(FOLDER, "mekanik_birim_fiyat_%s_%s.json" % (y, m))
    if not os.path.exists(pdf):
        print("PDF bulunamadi:", pdf); sys.exit(1)
    for email, kinds in RECIPIENTS:
        files = []
        if "pdf" in kinds: files.append((pdf, "application/pdf"))
        if "json" in kinds and os.path.exists(jsn): files.append((jsn, "application/json"))
        if not files:
            continue
        kind_str = " + ".join(k.upper() for k in kinds)
        subj = "%s %s Mekanik Birim Fiyat Listesi (%s)" % (ayname, y, kind_str)
        text = "Merhaba,\n\n%s %s mekanik birim fiyat listesi (%s) ektedir.\n\nSaygılarımla / Best Regards / С уважением\nKRC" % (ayname, y, kind_str)
        try:
            r = send_one(email, subj, text, files)
            print(email, "-> single mail:", r.get("message_id"))
            continue
        except Exception as e:
            print(email, "single failed (%s), sending separately..." % e)
        for p, ct in files:
            kind = "PDF" if p.endswith(".pdf") else "JSON"
            s2 = "%s %s Mekanik Birim Fiyat Listesi (%s)" % (ayname, y, kind)
            t2 = "Merhaba,\n\n%s %s mekanik birim fiyat listesi (%s) ektedir.\n\nSaygılarımla / Best Regards / С уважением\nKRC" % (ayname, y, kind)
            r = send_one(email, s2, t2, [(p, ct)])
            print(email, "->", r.get("message_id"))

if __name__ == "__main__":
    main()