---
name: Unreal Mesh Importer
description: Batch import meshes, textures, and materials into Unreal Engine 5.4 projects. Use this skill when the user wants to import large numbers of FBX meshes and textures (TGA, PNG) into Unreal Engine, with automatic naming convention enforcement (SM_ prefix), material instance creation, and texture assignment. Handles the full pipeline from file preparation through Unreal import to material assembly.
---

# Unreal Mesh Importer

Batch-import FBX meshes and textures (TGA, PNG) into Unreal Engine 5.4 with automatic naming, material creation, and texture assignment.

## Documentation

- [README.md](file:///C:/Users/oscar/AppData/Roaming/LobsterAI/SKILLs/unreal-mesh-importer/README.md) — High-level feature overview and user guide.
- [CHANGELOG.md](file:///C:/Users/oscar/AppData/Roaming/LobsterAI/SKILLs/unreal-mesh-importer/CHANGELOG.md) — Chronological history of all updates and fixes.
- [SKILL.md](file:///C:/Users/oscar/AppData/Roaming/LobsterAI/SKILLs/unreal-mesh-importer/SKILL.md) — Detailed technical implementation and workflow.

All future updates to the skill must be recorded in the `CHANGELOG.md` file.

## Prerequisites

- Unreal Engine 5.4 with Python Editor Scripting Plugin enabled
- Python 3.9+ on the host machine (for the preparation step)

Enable the plugin: Edit > Plugins > search "Python Editor Script Plugin" > enable > restart editor.

## Overview

The import process has 3 phases:

1. **Prepare** (runs outside Unreal) — scan source folder, rename FBX files to SM_ convention, validate textures, detect physical materials, generate manifest
2. **Import** (runs inside Unreal) — import meshes into /Mesh, textures into /Texture, with correct settings
3. **Assemble** (runs inside Unreal) — create Material Instances (MI_), assign parent PBR_BASE, connect textures, assign per-asset physical materials

All scripts are in the `scripts/` directory relative to this SKILL.md.

## Workflow

### Step 1: Gather Information

Ask the user for these values if not already known:

| Parameter | Example | Required |
|-----------|---------|----------|
| Source folder (assets on disk) | `C:\Assets\MyProps` | Yes |
| Unreal destination base (Content Browser) | `/Engine/Scenes/Prop` | Yes |
| Parent material path | `/Engine/Scenes/Prop/Content/Common/Materials/M_PBR_Base` | Only for material step (default: M_PBR_Base) |

The destination base is the root Props folder. Each asset is automatically routed to a sub-folder (e.g. `Box`, `Container`, `Lighting`) based on its name using `references/destination_folder_map.json`. Each sub-folder contains `Mesh`, `Material`, `Texture` sub-folders. Unreal auto-creates folders on import.

### Step 2: Prepare Assets

Run the preparation script on the host machine:

```bash
python "<SKILLS_DIR>/unreal-mesh-importer/scripts/prepare_assets.py" "<SOURCE_FOLDER>"
```

Replace `<SKILLS_DIR>` with the absolute path to the skills directory, and `<SOURCE_FOLDER>` with the user's asset folder.

This script:
- Scans recursively for `.fbx` and texture files (`.tga`, `.png`)
- Renames FBX files: if name doesn't start with `SM_`, replaces known type prefix with `SM` (or prepends `SM_` if no known prefix)
- Validates texture names start with `T`
- Classifies textures by suffix: `_D` = BaseColor, `_NRM` = MixMap
- Detects per-asset physical material from `references/phys_material_map.json` via keyword matching
- Associates textures to meshes by name similarity (handles mismatched naming, e.g. `WoodBox` ↔ `WoodenBox`)
- Writes `import_manifest.json` to the source folder (includes per-mesh `phys_material`, `base_texture`, `nrm_texture` fields)

Add `--dry-run` flag to preview without renaming.

Check output for warnings:
- "Hey, there are no meshes to import!" — no FBX files found
- "Hey, there are no textures to import!" — no texture files (TGA/PNG) found
- Texture naming warnings — files not starting with T prefix

Report any warnings to the user and ask if they want to proceed or fix issues.

### Step 3: Generate Unreal Import Script

Run the generator to produce a single self-contained script for Unreal:

```bash
python "<SKILLS_DIR>/unreal-mesh-importer/scripts/generate_unreal_script.py" "<SOURCE_FOLDER>/import_manifest.json" "<UNREAL_DEST_FOLDER>" --parent-material "<PARENT_MATERIAL_PATH>"
```

Add `--skip-materials` if material creation should be skipped (e.g., the user said "to be continued" on material assembly).

This produces `run_in_unreal.py` in the source folder.

### Step 4: Execute in Unreal

Instruct the user to:

1. Open their Unreal project
2. Go to **Tools > Execute Python Script** (or open the Python console: Window > Developer Tools > Output Log > Python tab)
3. Run the generated `run_in_unreal.py` script

The script executes these steps in order:
- **Import Meshes** — FBX files into `{dest}/Mesh/` with `import_materials = False`
- **Import Textures** — texture files (TGA/PNG) into `{dest}/Texture/`
- **Create Materials** (if not skipped) — MI_ instances with M_PBR_Base parent, texture assignment

### Step 5: Verify

After execution, ask the user to verify:
- Meshes appear in Content Browser under the Mesh folder
- Textures appear under the Texture folder
- Material Instances (if created) appear under the Material folder
- Material Instances have correct parent and texture assignments

## Naming Conventions

| Asset Type | Prefix | Example |
|------------|--------|---------|
| Static Mesh | `SM_` | `SM_Chair_01.fbx` |
| Texture (BaseColor) | `T_` + `_D` suffix | `T_Chair_01_D.tga` or `.png` |
| Texture (MixMap/Normal) | `T_` + `_NRM` suffix | `T_Chair_01_NRM.tga` or `.png` |
| Material Instance | `MI_` | `MI_Chair_01` |

## Windows / Git Bash Note

When running scripts via Git Bash on Windows, MSYS auto-converts `/Game/...` paths to `D:/Git/Game/...`. The `generate_unreal_script.py` auto-fixes this. If issues persist, prefix the command with `MSYS_NO_PATHCONV=1`:

```bash
MSYS_NO_PATHCONV=1 python generate_unreal_script.py manifest.json /Game/Project/Folder
```

## Troubleshooting

- **"Hey, Parent Material cannot be found"** — M_PBR_Base not found at the specified path or common locations. The script also searches the Asset Registry by name. Ask user to right-click the parent material in Content Browser > Copy Reference and provide the path.
- **"Hey, there are no meshes to import!"** — No .fbx files found in source folder or subfolders. Verify the path.
- **"Hey, there are no textures to import!"** — No texture files (.tga/.png) found. Verify the path and file extensions.
- **Python plugin not enabled** — If Unreal can't run Python scripts, guide user to: Edit > Plugins > "Python Editor Script Plugin" > enable > restart.

## Script Reference

| Script | Runs In | Purpose |
|--------|---------|---------|
| `prepare_assets.py` | Host terminal | Rename FBX, validate, generate manifest |
| `generate_unreal_script.py` | Host terminal | Generate combined Unreal import script |
| `unreal_import_meshes.py` | Unreal Editor | Import FBX meshes (materials OFF) |
| `unreal_import_textures.py` | Unreal Editor | Import textures (TGA/PNG) |
| `unreal_create_materials.py` | Unreal Editor | Create MI_, assign parent + textures |
| `run_in_unreal.py` | Unreal Editor | Auto-generated orchestrator (all steps) |

## Material Assembly (Steps 13-20)

- Step 13: Create Material Instance in the Material sub-folder
- Step 14: Name it MI_ (same name as mesh, SM_ replaced with MI_). E.g. SM_Props_WaterTank_01 → MI_Props_WaterTank_01
- Step 15: Assign parent material M_PBR_Base. Search: exact path → common locations → Asset Registry. Error: "Hey, Parent Material cannot be found"
- Step 16: Toggle on tBaseMap and tMixMap static switch parameters
- Step 17: Assign Base texture (_D suffix) to tBaseMap parameter
- Step 18: Assign MixMap texture (_NRM suffix) to tMixMap parameter
- Step 19: Assign Physical Material per asset. The correct PM_ is detected automatically from the asset name using keyword matching (see Physical Material Mapping below). Search: common locations → Asset Registry. Warns but continues if not found.
- Step 20: Assign the MI to the imported mesh material slot 0. If multiple material slots exist, remove extras keeping only slot 0.

## Physical Material Mapping

Each imported mesh is assigned a physical material automatically based on its name. The mapping rules live in `references/phys_material_map.json`.

**How it works:**
1. During the **Prepare** step, `prepare_assets.py` loads the mapping table and matches keywords from each mesh name against the entries
2. The matched `PM_` name is written per-mesh into `import_manifest.json`
3. During the **Assemble** step, `unreal_create_materials.py` reads the per-asset `phys_material` field and looks up the correct `PhysicalMaterial` asset in the project

**Keyword matching logic:**
- Strip prefixes (`SM_`, `Props_`, etc.) and split the name by underscores
- Exact word match scores 3, substring match scores 2, partial match scores 1
- Minimum score of 2 required; otherwise defaults to `PM_Metal01`

**Example matches:**
- `SM_Props_WaterTank_01` → `PM_Metal01` (keyword "tank")
- `SM_Props_WoodFence_01` → `PM_Wood01` (keyword "wood", "fence_wood")
- `SM_Props_StoneBoulder_01` → `PM_Stone` (keywords "stone", "boulder")
- `SM_Props_PlasticBarrel_01` → `PM_Plastic01` (keyword "plastic")

**Supported material types (29 entries):** Default, Brick, Dirt, Metal, Wood, Sand, Shield, Wire Mesh, Water, Grass, Ice, Glass, Plastic, Paper, Gypsum, Cement/Concrete, Fabric, Plant, Stone, Marble/Tile, Emissive, Ceramic, Pebble, Mud, Thin Metal, Destructible Glass, and more.

To override per-asset detection, manually edit the `phys_material` field in `import_manifest.json` before generating the Unreal script.

**Asset search strategy for PM_ assets:**
1. Common locations (Engine/Game content folders)
2. Asset Registry scan by name
3. Results are cached per session for performance

## Texture-to-Mesh Association

Textures are associated to meshes during the **Prepare** step, written into the manifest as `base_texture` and `nrm_texture` fields. This handles cases where texture names don't exactly match mesh names (common with artist naming inconsistencies).

**Association logic (in priority order):**
1. Exact core name match (e.g. `SM_Props_Chair_01` ↔ `T_Props_Chair_01_D`) — score 1.0
2. Word-level fuzzy match with common prefix detection (e.g. `WoodBox` ↔ `WoodenBox` share the "wood" prefix) — score 0.3–0.9
3. Single-mesh fallback: if only 1 mesh exists and textures remain unassigned, assign them automatically

**Minimum similarity threshold:** 0.3 (below this, textures are not associated)

**Multi-asset support:** When multiple meshes and textures are present, each texture is assigned to its best-matching mesh. Already-assigned textures are excluded from subsequent matches to prevent duplicates.

To override associations, manually edit the `base_texture` and `nrm_texture` fields in `import_manifest.json` before generating the Unreal script.

## Destination Folder Routing

Each asset is automatically routed to an appropriate sub-folder under the Props root based on its name. The mapping rules live in `references/destination_folder_map.json`.

**How it works:**
1. During **Prepare**, `prepare_assets.py` matches keywords from the asset name against 20 folder categories
2. The matched folder name is written per-mesh into `import_manifest.json` as `dest_subfolder`
3. During **Import** and **Assemble**, each asset goes to `{base}/{subfolder}/Mesh`, `{base}/{subfolder}/Texture`, `{base}/{subfolder}/Material`

**Available folders (20):** Barrel, Barrier, Box, Container, Decal, Decoration, Electronic, Fence, Furniture, Lighting, Machinery, Military, Module, Office, Road, Sign, Street, Structure, Sundries, Toy

**Example routing:**
- `SM_Props_WoodBox_01_A` → `Box` (keyword "box")
- `SM_Props_WaterTank_01` → `Container` (keyword "tank", "watertank")
- `SM_Props_StreetLight_04` → `Lighting` (keyword "streetlight", "light")
- `SM_Props_Chainlink_03` → `Fence` (keyword "chainlink")

**Default:** `Decoration` (catch-all for assets that don't match any category)

To override, edit the `dest_subfolder` field in `import_manifest.json` before generating the Unreal script.
