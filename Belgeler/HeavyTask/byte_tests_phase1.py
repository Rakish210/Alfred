# Byte — Test Suite Skeleton (Phase 1)
import os, json, tempfile
import byte_tracker_phase1 as bt

def setup_module():
    # redirect data file
    bt.DATA_FILE = os.path.join(tempfile.gettempdir(), "test_tasks.json")
    if os.path.exists(bt.DATA_FILE):
        os.remove(bt.DATA_FILE)

def test_add_and_list():
    bt.add_task("X1", "Test task", "Byte", status="open")
    assert len(bt.list_tasks()) == 1
    assert bt.list_tasks(status="open")[0]["id"] == "X1"

def test_update_status():
    bt.update_status("X1", "done")
    assert bt.list_tasks(status="done")[0]["id"] == "X1"

def test_summary():
    s = bt.summary()
    assert s["done"] == 1

def test_export_csv():
    bt.export_csv(os.path.join(tempfile.gettempdir(), "out.csv"))
    assert os.path.exists(os.path.join(tempfile.gettempdir(), "out.csv"))

if __name__ == "__main__":
    setup_module()
    test_add_and_list()
    test_update_status()
    test_summary()
    test_export_csv()
    print("All tests PASSED")
