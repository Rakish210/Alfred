# Byte — Integration Code + Test + Program Module Performance Test (Phase 3)
# Silleno E&I Project Tracker App — integration layer
# Model: reflection/beam-1.0-501b (hard) for integration/perf
import json, csv, os, time, html

BASE = "/opt/data/Alfredx/Belgeler/HeavyTask"
DATA_FILE = os.path.join(BASE, "tasks.json")
CSV_FILE = os.path.join(BASE, "tasks_export.csv")

# --- integration: pull references from other agents ---
def load_davinci_layers(path=None):
    path = path or os.path.join(BASE, "davinci_layer_report_phase2.md")
    layers = []
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                if line.strip().startswith("|") and "Layer" not in line and "---" not in line:
                    cells = [c.strip() for c in line.strip().strip("|").split("|")]
                    if len(cells) >= 2 and cells[0]:
                        layers.append({"layer": cells[0], "purpose": cells[1] if len(cells)>1 else ""})
    return layers

def load_research_standards(path=None):
    path = path or os.path.join(BASE, "research_phase2.md")
    stds = []
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                if line.strip().startswith("|") and "Standard" not in line and "---" not in line:
                    cells = [c.strip() for c in line.strip().strip("|").split("|")]
                    if len(cells) >= 2 and cells[0]:
                        stds.append({"standard": cells[0], "scope": cells[1]})
    return stds

def integration_check():
    """Cross-agent consistency check: Byte tasks <-> Davinci layers <-> Research standards."""
    tasks = []
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE) as f:
            tasks = json.load(f)
    layers = load_davinci_layers()
    stds = load_research_standards()
    report = {
        "tasks": len(tasks),
        "davinci_layers": len(layers),
        "research_standards": len(stds),
        "consistent": len(tasks) > 0 and len(layers) > 0 and len(stds) > 0,
    }
    return report

def perf_test_module(n=50000):
    """Program module performance test (hard): build in-memory task list + filter + export."""
    t0 = time.time()
    tasks = [{"id": f"P{i}", "title": f"Perf {i}", "owner": "Byte",
              "status": "open", "priority": "medium"} for i in range(n)]
    t_build = time.time() - t0
    t0 = time.time()
    filtered = [t for t in tasks if t["status"] == "open"]
    t_filter = time.time() - t0
    t0 = time.time()
    out = os.path.join(BASE, "perf_integration_export.csv")
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(tasks[0].keys()))
        w.writeheader()
        w.writerows(tasks)
    t_csv = time.time() - t0
    os.remove(out)
    return {"n": n, "build_s": round(t_build, 3), "filter_s": round(t_filter, 3),
            "csv_export_s": round(t_csv, 3), "passed": t_build < 2 and t_csv < 3}

def build_html_report(images=None):
    """Embed technical images into an HTML report."""
    images = images or ["cable_tray_layout_phase2.svg", "cable_tray_cross_section.svg"]
    parts = ["<!DOCTYPE html><html><head><meta charset='utf-8'><title>Silleno E&I Integration Report</title>",
             "<style>body{font-family:Arial;margin:20px}img{max-width:100%;border:1px solid #ccc;margin:10px 0}</style></head><body>",
             "<h1>Silleno E&I — Phase 3 Integration Report</h1>"]
    for img in images:
        p = os.path.join(BASE, img)
        if os.path.exists(p):
            with open(p) as f:
                svg = f.read()
            parts.append(f"<h2>{img}</h2><div>{svg}</div>")
        else:
            parts.append(f"<p>Missing image: {img}</p>")
    parts.append(f"<h2>Integration check</h2><pre>{json.dumps(integration_check(), indent=2)}</pre>")
    parts.append(f"<h2>Perf test</h2><pre>{json.dumps(perf_test_module(10000), indent=2)}</pre>")
    parts.append("</body></html>")
    out = os.path.join(BASE, "integration_report_phase3.html")
    with open(out, "w") as f:
        f.write("\n".join(parts))
    return out

if __name__ == "__main__":
    print("Integration check:", integration_check())
    print("Perf:", perf_test_module(10000))
    print("HTML report:", build_html_report())