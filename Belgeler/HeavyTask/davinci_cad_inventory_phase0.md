# Cable Tray Standards & Layer Templates — Davinci (Phase 0)
## Silleno E&I Project

### Standards
- IEC 61537:2023 — Cable management: cable tray systems and cable ladder systems
- NEMA VE 1 — Metal cable tray systems
- NEC Article 392 — Cable trays
- EN 61537 — European harmonized

### CAD File Inventory (Phase 0)
| File | Purpose | Status |
|------|---------|--------|
| cable_tray_layout.dxf | Main cable tray layout draft | Phase 1 |
| layer_template.dxf | Layer definitions | Phase 0 |
| cable_tray_detail.dxf | Detail views | Phase 2+ |

### Layer Template
| Layer Name | Color | Linetype | Purpose |
|------------|-------|----------|---------|
| CT-TRAY | 1 (Red) | Continuous | Cable tray centerline |
| CT-SUPPORT | 2 (Yellow) | Continuous | Supports/hangers |
| CT-CABLE | 3 (Green) | Continuous | Cable runs |
| CT-ANNOT | 7 (White) | Continuous | Annotations/dimensions |
| CT-BORDER | 8 (Gray) | Continuous | Title block/border |
| CT-DETAIL | 5 (Blue) | Dashed | Detail references |

### Cable Tray Types
- Ladder tray (heavy duty, > 600mm width)
- Solid bottom tray (EMI/RFI shielding)
- Wire mesh tray (ventilation, light loads)
- Channel/strut tray (small runs)

### Phase 0 Checkpoint C0: Davinci READY
- Standards identified: IEC 61537:2023, NEMA VE 1, NEC 392
- Layer template defined (6 layers)
- File inventory created
