import json, urllib.request, urllib.parse, time

KEY = open("/opt/data/.env").read().split("AGENTMAIL_API_KEY=",1)[1].splitlines()[0].strip()
INBOX = "krc_info@agentmail.to"
BASE = "https://api.agentmail.to/v0/inboxes/%s/messages" % urllib.parse.quote(INBOX, safe="")

def list_page(token=None):
    url = BASE + "?limit=100"
    if token:
        url += "&page_token=" + urllib.parse.quote(token)
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + KEY})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

def delete(mid):
    url = BASE + "/" + urllib.parse.quote(mid, safe="")
    req = urllib.request.Request(url, method="DELETE", headers={"Authorization": "Bearer " + KEY})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code

total = 0
token = None
while True:
    data = list_page(token)
    msgs = data.get("messages", [])
    if not msgs:
        break
    for m in msgs:
        mid = m["message_id"]
        code = delete(mid)
        total += 1
        print("deleted", mid, code)
    token = data.get("next_page_token")
    if not token:
        break
    time.sleep(0.5)

print("TOTAL DELETED:", total)