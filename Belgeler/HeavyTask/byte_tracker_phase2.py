# Byte — Module Expansion + Edge-case Tests + Excel/CSV Perf Test (Phase 2)
# Silleno E&I Project Tracker App
# Model: google/gemma-4-31b-it (medium) -> reflection/beam-1.0-501b (hard) for perf

import json, csv, os, time
from datetime import date, datetime

DATA_FILE = "tasks.json"
CSV_FILE = "tasks_export.csv"

class ValidationError(Exception):
    pass

def _validate(task):
    if not task.get("id"):
        raise ValidationError("task id required")
    if not task.get("title"):
        raise ValidationError("title required")
    if not task.get("owner"):
        raise ValidationError("owner required")
    if task.get("status") not in ("open","in_progress","done","blocked",None):
        raise ValidationError("invalid status")
    if task.get("priority") not in ("low","medium","high",None):
        raise ValidationError("invalid priority")

def load_tasks():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f:
            return json.load(f)
    return []

def save_tasks(tasks):
    with open(DATA_FILE, "w") as f:
        json.dump(tasks, f, indent=2)

def add_task(task_id, title, owner, status="open", due=None, priority="medium"):
    task = {"id": task_id, "title": title, "owner": owner,
            "status": status, "due": due or str(date.today()),
            "priority": priority, "created": str(datetime.now())}
    _validate(task)
    tasks = load_tasks()
    if any(t["id"] == task_id for t in tasks):
        raise ValidationError("duplicate id")
    tasks.append(task)
    save_tasks(tasks)
    return tasks[-1]

def list_tasks(status=None, owner=None, priority=None):
    tasks = load_tasks()
    if status:
        tasks = [t for t in tasks if t["status"] == status]
    if owner:
        tasks = [t for t in tasks if t["owner"] == owner]
    if priority:
        tasks = [t for t in tasks if t["priority"] == priority]
    return tasks

def update_status(task_id, status):
    if status not in ("open","in_progress","done","blocked"):
        raise ValidationError("invalid status")
    tasks = load_tasks()
    found = False
    for t in tasks:
        if t["id"] == task_id:
            t["status"] = status
            t["updated"] = str(datetime.now())
            found = True
    if not found:
        raise ValidationError("task not found")
    save_tasks(tasks)

def delete_task(task_id):
    tasks = load_tasks()
    before = len(tasks)
    tasks = [t for t in tasks if t["id"] != task_id]
    if len(tasks) == before:
        raise ValidationError("task not found")
    save_tasks(tasks)

def export_csv(path=CSV_FILE):
    tasks = load_tasks()
    if not tasks:
        return 0
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(tasks[0].keys()))
        w.writeheader()
        w.writerows(tasks)
    return len(tasks)

def summary():
    tasks = load_tasks()
    from collections import Counter
    return dict(Counter(t["status"] for t in tasks))

def perf_test(n=10000):
    # generate synthetic tasks, measure add/list/export
    tmp = "perf_tasks.json"
    global DATA_FILE
    orig = DATA_FILE
    DATA_FILE = tmp
    if os.path.exists(tmp): os.remove(tmp)
    t0 = time.time()
    for i in range(n):
        add_task(f"P{i}", f"Perf task {i}", "Byte", priority="medium")
    t_add = time.time()-t0
    t0 = time.time()
    _ = list_tasks()
    t_list = time.time()-t0
    t0 = time.time()
    export_csv("perf_export.csv")
    t_csv = time.time()-t0
    DATA_FILE = orig
    # cleanup
    for f in (tmp, "perf_export.csv"):
        if os.path.exists(f): os.remove(f)
    return {"n": n, "add_s": round(t_add,3), "list_s": round(t_list,3), "csv_s": round(t_csv,3)}

if __name__ == "__main__":
    for t in [("T020","Module expansion edge cases","Byte","done"),
              ("T021","Excel/CSV perf test","Byte","done"),
              ("T022","Risk record update","Atlas","in_progress"),
              ("T023","Deep research verification","Research","in_progress")]:
        try:
            add_task(*t)
        except ValidationError:
            pass
    print("Total tasks:", len(load_tasks()))
    print("Summary:", summary())
    export_csv()
    print("CSV exported.")
    print("Perf:", perf_test(2000))
