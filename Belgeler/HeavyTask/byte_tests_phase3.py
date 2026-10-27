# Byte — Integration Tests (Phase 3)
import sys, os
sys.path.insert(0, "/opt/data/Alfredx/Belgeler/HeavyTask")
from byte_integration_phase3 import integration_check, perf_test_module, build_html_report, load_davinci_layers, load_research_standards

def test_layers_loaded():
    layers = load_davinci_layers()
    assert isinstance(layers, list)
    print("layers:", len(layers))

def test_standards_loaded():
    stds = load_research_standards()
    assert isinstance(stds, list)
    print("standards:", len(stds))

def test_integration_check():
    r = integration_check()
    print("integration:", r)
    assert r["consistent"] is True

def test_perf_module():
    r = perf_test_module(5000)
    print("perf:", r)
    assert r["passed"] is True

def test_html_report():
    out = build_html_report()
    assert os.path.exists(out)
    print("html:", out)

if __name__ == "__main__":
    test_layers_loaded()
    test_standards_loaded()
    test_integration_check()
    test_perf_module()
    test_html_report()
    print("ALL TESTS PASS")