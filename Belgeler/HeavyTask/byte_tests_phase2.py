# Byte — Edge-case Test Suite (Phase 2)
import os, json, tempfile
import byte_tracker_phase2 as bt

def setup_module():
    bt.DATA_FILE = os.path.join(tempfile.gettempdir(), "test_tasks_p2.json")
    if os.path.exists(bt.DATA_FILE):
        os.remove(bt.DATA_FILE)

def test_add_validation():
    try:
        bt.add_task("", "t", "Byte")
        assert False
    except bt.ValidationError:
        pass
    bt.add_task("E1", "Edge task", "Byte")
    assert len(bt.list_tasks()) == 1

def test_duplicate_id():
    try:
        bt.add_task("E1", "dup", "Byte")
        assert False
    except bt.ValidationError:
        pass

def test_invalid_status():
    try:
        bt.add_task("E2", "t", "Byte", status="bogus")
        assert False
    except bt.ValidationError:
        pass

def test_delete_and_update():
    bt.update_status("E1", "done")
    assert bt.list_tasks(status="done")[0]["id"] == "E1"
    bt.delete_task("E1")
    assert bt.list_tasks() == []

def test_perf():
    r = bt.perf_test(500)
    assert r["n"] == 500
    assert r["add_s"] >= 0

if __name__ == "__main__":
    setup_module()
    test_add_validation()
    test_duplicate_id()
    test_invalid_status()
    test_delete_and_update()
    test_perf()
    print("All Phase 2 tests PASSED")
