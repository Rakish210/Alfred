---
name: vps-cad-dwg-processing
description: "Use when processing CAD/DWG files on VPS: DWG→DXF, BOM."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [vps, cad, dwg, dxf, bom, librecad, xvfb, conversion]
---

# VPS CAD/DWG Processing

## When to Use

Use when the user wants to process CAD files (DWG/DXF) on a VPS: convert DWG to DXF, extract Bill of Materials (BOM), run CAD tools headless. Also use when the user asks about CAD file processing, DWG conversion, or BOM extraction on a Linux server.

## Standing rules

1. **Headless environment.** VPS has no display. GUI CAD tools (LibreCAD) require Xvfb (virtual framebuffer) to run.
2. **No ODA without account.** ODA File Converter (best DWG→DXF) requires free account registration. Linux version not downloadable without login.
3. **DWG→DXF pipeline.** LibreCAD + Xvfb is the free headless option. ODA is the most accurate but requires account.
4. **BOM extraction.** Requires DXF (not DWG). Use ezdxf to parse DXF, extract block attributes, generate Excel BOM with openpyxl.
5. **Gotenberg is PDF/Office only.** It cannot convert DWG/DXF. For DWG use LibreDWG/ODA; do not route DWG through Gotenberg.
6. **Convertio is reserved** for jpg/png→DXF only (per standing convention). For other conversions pick the appropriate method.
7. **Files stay on VPS.** Never upload user files to external services. All processing on VPS.

## Procedure

### 1. Install Xvfb (virtual display)

On VPS (as root via deploy + sudo):
```bash
apt install -y xvfb
```

### 2. DWG→DXF conversion options

**LibreCAD does NOT have a reliable CLI DWG→DXF conversion command.** The `-convert` flag is not consistently available. LibreCAD is GUI-only; Xvfb allows it to run headless but does not enable automated batch conversion.

**Working methods (in order of preference):**

1. **LibreDWG (open source, CLI):** `dwg2dxf` tool. In this environment it is installed at `/opt/data/bin/dwg2dxf`; if that path is missing, build from source and run `sudo ldconfig`. Command: `/opt/data/bin/dwg2dxf input.dwg` — it writes `input.dxf` beside the DWG. Conversion emits many "Unstable Class object" warnings but still succeeds; verify the `.dxf` exists and is non-empty. **Recommended for automated pipeline.**
2. **ODA File Converter (best accuracy, CLI):** Requires free ODA account (login). Download Linux DEB/AppImage from oda.com. Command: `ODAFileConverter /input/ /output/ ACAD2018 DXF 0 1`
3. **LibreCAD GUI (manual):** Open DWG in LibreCAD GUI, Save As DXF. Requires local desktop or Xvfb + GUI automation.
4. **Online converters (Zamzar, CloudConvert):** No setup, but privacy risk and file size limits.

### 3. BOM extraction (Python + ezdxf)

Install dependencies:
```bash
pip3 install ezdxf openpyxl pandas
```

Python script for BOM extraction:
```python
import ezdxf
import pandas as pd
from openpyxl import Workbook

doc = ezdxf.readfile('input.dxf')
msp = doc.modelspace()

bom_items = []
for insert in msp.query('INSERT'):
    attrs = {}
    for attr in insert.attribs:
        attrs[attr.dxf.tag] = attr.dxf.text
    attrs['block_name'] = insert.dxf.name
    attrs['quantity'] = 1
    bom_items.append(attrs)

# Group and count
df = pd.DataFrame(bom_items)
bom = df.groupby(['block_name']).agg({'quantity': 'sum'}).reset_index()

# Export to Excel
wb = Workbook()
ws = wb.active
ws.title = 'BOM'
for r, row in enumerate(bom.itertuples(index=False), start=1):
    for c, val in enumerate(row, start=1):
        ws.cell(row=r, column=c, value=val)
wb.save('bom.xlsx')
```

### 4. Available engineering tools (apt)

| Tool | Package | Purpose | Status on VPS |
|------|---------|---------|---------------|
| Python3 + NumPy/SciPy/Matplotlib | python3-numpy python3-scipy python3-matplotlib | Scientific computing | ✅ Installed |
| Python3-Pint | python3-pint | Unit conversion | ✅ Installed |
| Python3-Fluids | python3-fluids | Fluid mechanics | ✅ Installed |
| ezdxf | pip3 install ezdxf | DXF read/write, BOM extraction | ✅ Installed |
| openpyxl | pip3 install openpyxl | Excel file creation | ✅ Installed |
| pandas | pip3 install pandas | Data processing | ✅ Installed |
| ParaView | paraview | 3D visualization | ✅ Installed |
| LibreCAD | librecad | 2D CAD (GUI only, needs Xvfb) | ✅ Installed |
| ODA File Converter | manual (oda.com) | Best DWG→DXF (requires account) | ❌ Not installed |
| LibreDWG (dwg2dxf) | build from source | DWG→DXF (CLI) | ✅ Installed (/opt/data/bin/dwg2dxf) |
| OpenSCAD | openscad | Parametric 3D CAD (script) | ❌ Not installed |
| Gmsh | gmsh | Mesh generation | ❌ Not installed |
| CalculiX | calculix-ccx calculix-cgx | FEA solver | ❌ Not installed |
| Octave | octave | MATLAB alternative | ❌ Not installed |
| OpenFOAM | openfoam | CFD | ❌ Not installed |
| KiCad | kicad | PCB design | ❌ Not installed |
| ngspice | ngspice | Circuit simulation | ❌ Not installed |
| SolveSpace | solvespace | Parametric CAD | ❌ Not installed |
| MeshLab | meshlab | 3D mesh processing | ❌ Not installed |

### 5. DWG→DXF alternatives

| Method | Pros | Cons |
|--------|------|------|
| LibreCAD + Xvfb | Free, local, no account | GUI-based, conversion quality varies |
| ODA File Converter | Best accuracy, CLI support | Requires free account/login |
| Online converters (Zamzar, CloudConvert) | No setup needed | Privacy risk, file size limits |

## Pitfalls

- **LibreCAD is GUI-only.** Cannot run in headless environment without Xvfb. Always use `xvfb-run -a` wrapper.
- **ezdxf reads DXF, not DWG.** Must convert DWG→DXF first. No Python library can read DWG natively.
- **Block attributes required for BOM.** AutoCAD drawing must have block references with attributes (material code, description, quantity). Without attributes, only block names can be extracted.
- **ODA Linux version behind login.** The download page only shows Windows/Mac without login. Free account (trial) required for Linux/DEB download.
- **pip3 on Ubuntu 24.04.** System Python is externally-managed. Use `--break-system-packages` flag or install to user directory (`pip3 install --user`).
- **Xvfb display number.** Use `xvfb-run -a` which auto-selects display number. Manual `Xvfb :99` may conflict if display already in use.
- **LibreCAD has NO CLI conversion command.** Despite having Xvfb for headless running, LibreCAD cannot convert DWG→DXF from command line. The `-convert` flag is not consistently available. Do not rely on LibreCAD for automated conversion.
- **LibreDWG build takes ~2 hours.** Source compilation on VPS is slow. SSH sessions time out — run `make` in background with `nohup make -j2 > /tmp/libredwg-build.log 2>&1 &` and poll the log with `read_file` for completion. After `sudo make install`, run `sudo ldconfig` to register shared libraries (otherwise `libredwg.so.0` not found). Build succeeded on Ubuntu 24.04; `dwg2dxf` installed at `/usr/local/bin/dwg2dxf`.
- **DXF output can be huge and layer-rich.** A converted MEP drawing may be hundreds of MB with 1500+ layers. Count entities/layers before BOM extraction and filter by layer/block name; parsing the entire file into memory at once can be expensive. `ezdxf` is preferred, but a plain-text DXF scan is enough for layer/entity counts when `ezdxf` is unavailable.
- **ODA Linux version requires login.** The download page only shows Windows/Mac without authentication. Free account registration is required for Linux/DEB download. ODA's "Free Trial" is for paid SDK products, not the File Converter.
- **pip3 on Ubuntu 24.04.** System Python is externally-managed. Use `--break-system-packages` flag or install to user directory (`pip3 install --user`).