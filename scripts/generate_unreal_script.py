"""
generate_unreal_script.py - Generate a single Unreal Python script for import

This script runs OUTSIDE Unreal. It reads the manifest and generates a
self-contained Python script that can be executed inside Unreal Editor.
This avoids the need to configure paths inside Unreal manually.

Usage:
    python generate_unreal_script.py <manifest_path> <unreal_dest_folder> [--parent-material <path>] [--skip-materials]

Output:
    Writes 'run_in_unreal.py' next to the manifest. User copies this one
    file into Unreal Editor > Execute Python Script.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path


def fix_msys_path(path: str) -> str:
    """
    Fix MSYS/Git Bash path conversion on Windows.
    Git Bash converts /Game/... to D:/Git/Game/... automatically.
    This detects and reverses that conversion for Unreal Content Browser paths.
    """
    # Unreal paths should start with /Game/ or /Engine/
    # If MSYS converted it, it will look like X:/something/Game/...
    match = re.match(r'^[A-Za-z]:[/\\].*?[/\\](Game|Engine)([/\\].*)', path)
    if match:
        return "/" + match.group(1) + match.group(2).replace("\\", "/")
    # If already correct format, return as-is
    if path.startswith("/Game/") or path.startswith("/Engine/"):
        return path
    return path


def main():
    parser = argparse.ArgumentParser(
        description="Generate a self-contained Unreal import script"
    )
    parser.add_argument("manifest_path", help="Path to import_manifest.json")
    parser.add_argument("unreal_dest_folder", help="Unreal Content Browser destination (e.g. /Game/Project/Props)")
    parser.add_argument("--parent-material", default="/Engine/Scenes/Prop/Content/Common/Materials/M_PBR_Base",
                        help="Unreal path to parent material (default: M_PBR_Base)")
    parser.add_argument("--phys-material", default="/Engine/Scenes/Prop/Content/Common/PhysicalMaterials/PM_Metal01",
                        help="Unreal path to physical material (default: PM_Metal01)")
    parser.add_argument("--skip-materials", action="store_true",
                        help="Skip material instance creation step")
    args = parser.parse_args()

    manifest_path = Path(args.manifest_path).resolve()
    if not manifest_path.is_file():
        print(f"ERROR: Manifest not found: {manifest_path}")
        sys.exit(1)

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    # Get paths to the Unreal scripts (same directory as this script)
    scripts_dir = Path(__file__).parent.resolve()
    mesh_script = scripts_dir / "unreal_import_meshes.py"
    texture_script = scripts_dir / "unreal_import_textures.py"
    material_script = scripts_dir / "unreal_create_materials.py"

    # Escape backslashes for Python string embedding
    manifest_escaped = str(manifest_path).replace("\\", "\\\\")
    dest_escaped = fix_msys_path(args.unreal_dest_folder)
    parent_escaped = fix_msys_path(args.parent_material)
    phys_escaped = fix_msys_path(args.phys_material)
    mesh_script_escaped = str(mesh_script).replace("\\", "\\\\")
    texture_script_escaped = str(texture_script).replace("\\", "\\\\")
    material_script_escaped = str(material_script).replace("\\", "\\\\")

    # Generate combined script
    lines = [
        '# Auto-generated Unreal Import Script',
        '# Source folder: {}'.format(manifest["source_folder"].replace("\\", "/")),
        '# Destination: {}'.format(dest_escaped),
        '# Meshes: {}'.format(manifest["mesh_count"]),
        '# Textures: {}'.format(manifest["texture_count"]),
        '# Execute in Unreal: Tools > Execute Python Script > select this file',
        '',
        '# Configuration',
        f'MANIFEST_PATH = r"{manifest_path}"',
        f'UNREAL_DEST_FOLDER = "{dest_escaped}"',
        f'PARENT_MATERIAL_PATH = "{parent_escaped}"',
        f'PHYS_MATERIAL_PATH = "{phys_escaped}"',
        '',
        'import unreal',
        '',
        '# Step 1: Import Meshes',
        f'unreal.log("=== Step 1: Importing Meshes ===")',
        f'exec(open(r"{mesh_script}").read())',
        '',
        '# Step 2: Import Textures',
        f'unreal.log("=== Step 2: Importing Textures ===")',
        f'exec(open(r"{texture_script}").read())',
        '',
    ]

    if not args.skip_materials:
        lines.extend([
            '# Step 3: Create Material Instances',
            f'unreal.log("=== Step 3: Creating Material Instances ===")',
            f'exec(open(r"{material_script}").read())',
            '',
        ])

    lines.extend([
        'unreal.log("=== All import steps complete! ===")',
    ])

    output_path = manifest_path.parent / "run_in_unreal.py"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"Generated Unreal script: {output_path}")
    print()
    print("Next steps:")
    print(f"  1. Open Unreal Editor with your project")
    print(f"  2. Go to Edit > Execute Python Script (or use Python console)")
    print(f"  3. Select: {output_path}")
    print(f"  4. Assets will be imported into: {args.unreal_dest_folder}")


if __name__ == "__main__":
    main()
