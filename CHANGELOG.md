# Changelog

All notable changes to the Unreal Mesh Importer skill will be documented in this file.

## [2026-03-09] - Destination Routing and Asset Association

### Added
- **Automatic Destination Folder Routing**: Assets are now automatically routed to one of 20 categories (Barrel, Barrier, Box, Container, Decal, Decoration, Electronic, Fence, Furniture, Lighting, Machinery, Military, Module, Office, Road, Sign, Street, Structure, Sundries, Toy) based on name keywords.
- **Reference File**: Created `references/destination_folder_map.json` to manage folder keywords.
- **Smart Texture-to-Mesh Association**: Implemented word-level fuzzy matching and longest common prefix detection to pair textures with meshes even when naming is inconsistent (e.g., `WoodBox` matching `WoodenBox`).
- **PNG Texture Support**: Expanded texture detection to include `.png` and `.PNG` files alongside `.tga`.
- **Documentation**: Added `README.md` and `CHANGELOG.md` to track functionality and updates.

### Fixed
- **Physical Material Mapping**: Added "box" to Wood keywords to ensure correct detection for `WoodBox` assets.
- **Tie-breaking Logic**: Improved keyword scoring with position-based tie-breaking (earlier words in the name carry more weight).
- **Material Parameter Naming**: Fixed issue where static switch parameters had inconsistent naming (`tBaseMap` vs `tBase Map`).

## [Initial Release] - Core Pipeline

### Added
- **prepare_assets.py**: External script to scan assets, rename FBX files, and generate `import_manifest.json`.
- **unreal_import_meshes.py**: Unreal script to import FBX files with materials disabled.
- **unreal_import_textures.py**: Unreal script to import TGA/PNG textures.
- **unreal_create_materials.py**: Unreal script to create MI_ instances, assign parent `M_PBR_Base`, and connect textures.
- **generate_unreal_script.py**: Orchestrator to combine all Unreal-side scripts into a single `run_in_unreal.py` file.
- **Physical Material Detection**: Initial implementation using keywords from `phys_material_map.json`.
- **Material Slot Cleanup**: Logic to remove extra material slots during mesh import.
