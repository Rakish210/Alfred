# Byte — Project Tracker Skeleton (Phase 0)
# Silleno E&I Project Tracker App

import json, csv, os
from datetime import date

DATA_FILE = "tasks.json"

def load_tasks():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f:
            return json.load(f)
    return []

def save_tasks(tasks):
    with open(DATA_FILE, "w") as f:
        json.dump(tasks, f, indent=2)

def add_task(task_id, title, owner, status="open", due=None):
    tasks = load_tasks()
    tasks.append({"id": task_id, "title": title, "owner": owner,
                  "status": status, "due": due or str(date.today())})
    save_tasks(tasks)
    return tasks[-1]

def list_tasks(status=None):
    tasks = load_tasks()
    if status:
        tasks = [t for t in tasks if t["status"] == status]
    return tasks

def update_status(task_id, status):
    tasks = load_tasks()
    for t in tasks:
        if t["id"] == task_id:
            t["status"] = status
    save_tasks(tasks)

if __name__ == "__main__":
    # seed
    add_task("T001", "Phase 0 prep", "Atlas", "done")
    add_task("T002", "Phase 1 temel yapi", "Byte", "open")
    print("Tasks:", len(load_tasks()))
    for t in load_tasks():
        print(t)
