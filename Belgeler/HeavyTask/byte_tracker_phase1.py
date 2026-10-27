# Byte — Main Project Tracker Module (Phase 1)
# Silleno E&I Project Tracker App

import json, csv, os
from datetime import date, datetime

DATA_FILE = "tasks.json"
CSV_FILE = "tasks_export.csv"

def load_tasks():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f:
            return json.load(f)
    return []

def save_tasks(tasks):
    with open(DATA_FILE, "w") as f:
        json.dump(tasks, f, indent=2)

def add_task(task_id, title, owner, status="open", due=None, priority="medium"):
    tasks = load_tasks()
    tasks.append({"id": task_id, "title": title, "owner": owner,
                  "status": status, "due": due or str(date.today()),
                  "priority": priority, "created": str(datetime.now())})
    save_tasks(tasks)
    return tasks[-1]

def list_tasks(status=None, owner=None):
    tasks = load_tasks()
    if status:
        tasks = [t for t in tasks if t["status"] == status]
    if owner:
        tasks = [t for t in tasks if t["owner"] == owner]
    return tasks

def update_status(task_id, status):
    tasks = load_tasks()
    for t in tasks:
        if t["id"] == task_id:
            t["status"] = status
            t["updated"] = str(datetime.now())
    save_tasks(tasks)

def export_csv(path=CSV_FILE):
    tasks = load_tasks()
    if not tasks:
        return
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(tasks[0].keys()))
        w.writeheader()
        w.writerows(tasks)

def summary():
    tasks = load_tasks()
    from collections import Counter
    return Counter(t["status"] for t in tasks)

if __name__ == "__main__":
    # seed phase 1
    for t in [("T010","Cable tray layout draft","Davinci","done"),
              ("T011","RFQ/NCR draft TR/EN","Nota","done"),
              ("T012","Milestone M1 record","Atlas","done"),
              ("T013","Standards research","Research","done"),
              ("T014","Technical images","Image","done")]:
        add_task(*t)
    print("Total tasks:", len(load_tasks()))
    print("Summary:", dict(summary()))
    export_csv()
    print("CSV exported.")
