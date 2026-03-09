"""
prepare_assets.py - Asset Preparation & Validation for Unreal Mesh Importer

Scans a source folder for .fbx and texture files (.tga, .png), renames FBX
files to follow SM_ naming convention, validates texture naming (T_ prefix),
and generates a manifest JSON for the Unreal import step.

Usage:
    python prepare_assets.py <source_folder> [--dry-run]

Output:
    - Renames .fbx files on disk to start with SM_
    - Prints warnings for any naming issues
    - Writes manifest.json to source_folder with discovered assets
"""

import os
import sys
import json
import argparse
import shutil
from pathlib import Path


def find_files(root_dir: str, extensions: list[str]) -> list[Path]:
    """Recursively find files with given extensions."""
    found = []
    for dirpath, _, filenames in os.walk(root_dir):
        for fname in filenames:
            if any(fname.lower().endswith(ext) for ext in extensions):
                found.append(Path(dirpath) / fname)
    return sorted(found)


def rename_fbx_to_sm(fbx_path: Path, dry_run: bool = False) -> tuple[Path, bool]:
    """
    Ensure FBX filename starts with SM_.
    If the name already starts with SM_, no change.
    If it starts with a known type prefix before '_' (e.g. SK_, PROP_, OBJ_, BP_),
    replace that prefix with SM.
    Otherwise, prepend SM_ to the full name.

    Returns (new_path, was_renamed).
    """
    stem = fbx_path.stem
    suffix = fbx_path.suffix  # .fbx / .FBX

    if stem.startswith("SM_"):
        return fbx_path, False

    # Known type prefixes that should be replaced with SM
    known_prefixes = ["SK_", "PROP_", "OBJ_", "BP_", "ST_", "MESH_", "MDL_", "GEO_"]

    replaced = False
    for prefix in known_prefixes:
        if stem.upper().startswith(prefix):
            new_stem = "SM_" + stem[len(prefix):]
            replaced = True
            break

    if not replaced:
        # No known prefix found — prepend SM_ to the entire name
        new_stem = "SM_" + stem

    new_path = fbx_path.parent / (new_stem + suffix)

    if not dry_run:
        if new_path.exists():
            print(f"  WARNING: Target already exists, skipping rename: {new_path}")
            return fbx_path, False
        shutil.move(str(fbx_path), str(new_path))
        print(f"  RENAMED: {fbx_path.name} -> {new_path.name}")
    else:
        print(f"  [DRY RUN] Would rename: {fbx_path.name} -> {new_path.name}")

    return new_path, True


def validate_texture_name(tga_path: Path) -> list[str]:
    """Validate texture naming conventions. Should start with T_ or T."""
    warnings = []
    stem = tga_path.stem
    if not stem.startswith("T_") and not stem.startswith("T"):
        warnings.append(
            f"Texture '{tga_path.name}' does not start with 'T' prefix. "
            f"Expected naming like T_AssetName_D.tga or T_AssetName_NRM.tga"
        )
    return warnings


def _load_reference(filename: str) -> dict:
    """Load a JSON reference file from the references/ directory."""
    ref_path = Path(__file__).parent.parent / "references" / filename
    if not ref_path.is_file():
        print(f"  WARNING: {filename} not found at {ref_path}")
        return None
    with open(ref_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_phys_material_map() -> dict:
    """Load the physical material mapping table from references."""
    return _load_reference("phys_material_map.json")


def load_destination_folder_map() -> dict:
    """Load the destination folder mapping table from references."""
    return _load_reference("destination_folder_map.json")


def detect_phys_material(asset_name: str, phys_map: dict) -> str:
    """
    Detect the physical material for an asset based on keyword matching.
    Scans the asset name (case-insensitive) against keywords in the mapping table.
    Returns the PM_ name (e.g. PM_Metal01) or the default if no match.
    """
    if not phys_map:
        return "PM_Metal01"

    name_lower = asset_name.lower()
    # Remove common prefixes for matching
    for prefix in ["sm_", "mi_", "t_", "props_", "prop_"]:
        if name_lower.startswith(prefix):
            name_lower = name_lower[len(prefix):]

    # Split into words by underscore for matching
    words = name_lower.replace("-", "_").split("_")

    best_match = None
    best_score = 0
    best_word_pos = len(words)  # position tie-break: index of earliest exact-word match

    for entry in phys_map.get("materials", []):
        score = 0
        earliest_word_idx = len(words)
        for keyword in entry.get("keywords", []):
            kw_lower = keyword.lower()
            # Exact word match scores higher
            if kw_lower in words:
                score += 3
                idx = words.index(kw_lower)
                if idx < earliest_word_idx:
                    earliest_word_idx = idx
            # Substring match in full name
            elif kw_lower in name_lower:
                score += 2
            # Partial word match (keyword is part of a word)
            else:
                for w in words:
                    if kw_lower in w or w in kw_lower:
                        score += 1
                        break

        # Prefer higher score; on tie, prefer entry with earlier exact-word match
        if score > best_score or (score == best_score and score >= 2 and earliest_word_idx < best_word_pos):
            best_score = score
            best_match = entry
            best_word_pos = earliest_word_idx

    if best_match and best_score >= 2:
        return best_match["phys_name"]

    return phys_map.get("default_phys_name", "PM_Metal01")


def detect_destination_folder(asset_name: str, folder_map: dict) -> str:
    """
    Detect the best destination sub-folder for an asset based on keyword matching.
    Uses same scoring approach as detect_phys_material.
    Returns a folder name (e.g. "Box", "Container", "Decoration").
    """
    if not folder_map:
        return folder_map.get("default_folder", "Decoration") if folder_map else "Decoration"

    name_lower = asset_name.lower()
    # Remove common prefixes
    for prefix in ["sm_", "mi_", "t_", "props_", "prop_"]:
        if name_lower.startswith(prefix):
            name_lower = name_lower[len(prefix):]

    words = name_lower.replace("-", "_").split("_")
    # Filter out pure digits and single chars
    words_clean = [w for w in words if w and not w.isdigit() and len(w) > 1]

    best_match = None
    best_score = 0
    best_word_pos = len(words_clean)

    for entry in folder_map.get("folders", []):
        score = 0
        earliest_word_idx = len(words_clean)
        folder_lower = entry["folder"].lower()

        for keyword in entry.get("keywords", []):
            kw_lower = keyword.lower()
            # Exact word match
            if kw_lower in words_clean:
                score += 3
                idx = words_clean.index(kw_lower)
                if idx < earliest_word_idx:
                    earliest_word_idx = idx
            # Substring match in full name
            elif kw_lower in name_lower:
                score += 2
            # Partial word match
            else:
                for w in words_clean:
                    if len(kw_lower) >= 3 and len(w) >= 3 and (kw_lower in w or w in kw_lower):
                        score += 1
                        break

        # Also check if the folder name itself appears in the asset name
        if folder_lower in words_clean:
            score += 3
        elif folder_lower in name_lower:
            score += 2

        if score > best_score or (score == best_score and score >= 2 and earliest_word_idx < best_word_pos):
            best_score = score
            best_match = entry
            best_word_pos = earliest_word_idx

    if best_match and best_score >= 2:
        return best_match["folder"]

    return folder_map.get("default_folder", "Decoration")


TEXTURE_EXTENSIONS = [".tga", ".TGA", ".png", ".PNG"]


def _extract_core_name(name: str) -> str:
    """
    Extract the core asset name by stripping prefixes (SM_, T_, Props_, etc.)
    and type suffixes (_D, _NRM, _N, _ORM, _E, numeric-only trailing segments).
    Returns lowercase string for comparison.
    """
    lower = name.lower()
    # Strip common prefixes
    for prefix in ["sm_", "mi_", "t_", "props_", "prop_"]:
        if lower.startswith(prefix):
            lower = lower[len(prefix):]
    # Strip known texture type suffixes
    for suffix in ["_d", "_nrm", "_n", "_orm", "_occ", "_e", "_emissive"]:
        if lower.endswith(suffix):
            lower = lower[: -len(suffix)]
            break
    # Strip trailing segments that are purely numeric (e.g. _01, _01_A stays as _01_a)
    return lower


def _longest_common_prefix_ratio(a: str, b: str) -> float:
    """Return ratio of longest common prefix length to shorter string length."""
    min_len = min(len(a), len(b))
    if min_len == 0:
        return 0.0
    common = 0
    for i in range(min_len):
        if a[i] == b[i]:
            common += 1
        else:
            break
    return common / min_len


def _name_similarity(mesh_name: str, tex_name: str) -> float:
    """
    Score how similar a mesh core name is to a texture core name.
    Uses word overlap with fuzzy matching for compound words.
    Returns 0.0–1.0.
    """
    m_core = _extract_core_name(mesh_name)
    t_core = _extract_core_name(tex_name)

    # Exact core match
    if m_core == t_core:
        return 1.0

    m_words = [w for w in m_core.replace("-", "_").split("_") if w and not w.isdigit() and len(w) > 1]
    t_words = [w for w in t_core.replace("-", "_").split("_") if w and not w.isdigit() and len(w) > 1]

    if not m_words or not t_words:
        return 0.0

    # Count shared words (case-insensitive)
    shared = 0
    for mw in m_words:
        best_word_score = 0
        for tw in t_words:
            if mw == tw:
                best_word_score = max(best_word_score, 1.0)
            elif len(mw) >= 3 and len(tw) >= 3:
                # One contains the other (e.g. "wood" in "wooden")
                if mw in tw or tw in mw:
                    best_word_score = max(best_word_score, 0.8)
                else:
                    # Common prefix ratio for compound words
                    # e.g. "woodbox" vs "woodenbox" share "wood" prefix
                    lcp = _longest_common_prefix_ratio(mw, tw)
                    if lcp >= 0.5:
                        best_word_score = max(best_word_score, lcp * 0.7)
        shared += best_word_score

    max_words = max(len(m_words), len(t_words))
    return shared / max_words if max_words > 0 else 0.0


def associate_textures_to_meshes(
    meshes: list[dict], textures: list[dict]
) -> list[dict]:
    """
    Associate textures to meshes via name similarity.
    Updates each mesh dict with 'base_texture' and 'nrm_texture' stems.

    Logic:
    1. For each mesh, find best-matching _D and _NRM textures by similarity
    2. If only 1 mesh and unassigned textures remain, assign them to it
    3. Minimum similarity threshold: 0.3
    """
    base_textures = [t for t in textures if t["type"] == "BaseColor"]
    nrm_textures = [t for t in textures if t["type"] == "MixMap"]

    # Track which textures are assigned
    assigned_base = set()
    assigned_nrm = set()

    for mesh in meshes:
        mesh_stem = mesh["stem"]

        # Find best base texture
        best_base = None
        best_base_score = 0.3  # minimum threshold
        for i, bt in enumerate(base_textures):
            if i in assigned_base:
                continue
            score = _name_similarity(mesh_stem, bt["stem"])
            if score > best_base_score:
                best_base_score = score
                best_base = (i, bt)

        # Find best NRM texture
        best_nrm = None
        best_nrm_score = 0.3
        for i, nt in enumerate(nrm_textures):
            if i in assigned_nrm:
                continue
            score = _name_similarity(mesh_stem, nt["stem"])
            if score > best_nrm_score:
                best_nrm_score = score
                best_nrm = (i, nt)

        if best_base:
            mesh["base_texture"] = best_base[1]["stem"]
            assigned_base.add(best_base[0])
        if best_nrm:
            mesh["nrm_texture"] = best_nrm[1]["stem"]
            assigned_nrm.add(best_nrm[0])

    # Fallback: if only 1 mesh and textures remain unassigned, assign them
    if len(meshes) == 1:
        mesh = meshes[0]
        if "base_texture" not in mesh and len(base_textures) == 1:
            mesh["base_texture"] = base_textures[0]["stem"]
            assigned_base.add(0)
        if "nrm_texture" not in mesh and len(nrm_textures) == 1:
            mesh["nrm_texture"] = nrm_textures[0]["stem"]
            assigned_nrm.add(0)

    return meshes


def classify_texture(tga_path: Path) -> str:
    """Classify texture type based on suffix before extension."""
    stem = tga_path.stem.upper()
    if stem.endswith("_D"):
        return "BaseColor"
    elif stem.endswith("_NRM") or stem.endswith("_N"):
        return "MixMap"
    elif stem.endswith("_ORM") or stem.endswith("_OCC"):
        return "OcclusionRoughnessMetallic"
    elif stem.endswith("_E") or stem.endswith("_EMISSIVE"):
        return "Emissive"
    else:
        return "Unknown"


def generate_manifest(
    source_folder: str,
    fbx_files: list[Path],
    texture_files: list[Path],
    phys_map: dict = None,
    folder_map: dict = None,
) -> dict:
    """Generate a manifest of all assets for the Unreal import step."""
    meshes = []
    for fbx in fbx_files:
        phys_name = detect_phys_material(fbx.stem, phys_map)
        dest_folder = detect_destination_folder(fbx.stem, folder_map)
        meshes.append({
            "file": str(fbx),
            "filename": fbx.name,
            "stem": fbx.stem,
            "relative_path": str(fbx.relative_to(source_folder)),
            "phys_material": phys_name,
            "dest_subfolder": dest_folder,
        })

    textures = []
    for tex in texture_files:
        tex_type = classify_texture(tex)
        textures.append({
            "file": str(tex),
            "filename": tex.name,
            "stem": tex.stem,
            "relative_path": str(tex.relative_to(source_folder)),
            "type": tex_type,
        })

    # Associate textures to meshes by name similarity
    meshes = associate_textures_to_meshes(meshes, textures)

    return {
        "source_folder": str(source_folder),
        "mesh_count": len(meshes),
        "texture_count": len(textures),
        "meshes": meshes,
        "textures": textures,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Prepare and validate assets for Unreal Mesh Importer"
    )
    parser.add_argument("source_folder", help="Path to the folder containing assets to import")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without renaming files")
    args = parser.parse_args()

    source_folder = Path(args.source_folder).resolve()
    if not source_folder.is_dir():
        print(f"ERROR: Source folder does not exist: {source_folder}")
        sys.exit(1)

    print(f"=== Unreal Mesh Importer - Asset Preparation ===")
    print(f"Source folder: {source_folder}")
    print(f"Mode: {'DRY RUN' if args.dry_run else 'LIVE'}")
    print()

    # --- Step 1: Find and rename FBX files ---
    print("--- Scanning for FBX files ---")
    fbx_files = find_files(source_folder, [".fbx", ".FBX"])
    if not fbx_files:
        print("WARNING: Hey, there are no meshes to import!")
    else:
        print(f"Found {len(fbx_files)} FBX file(s)")
        renamed_count = 0
        final_fbx = []
        for fbx in fbx_files:
            new_path, was_renamed = rename_fbx_to_sm(fbx, dry_run=args.dry_run)
            final_fbx.append(new_path)
            if was_renamed:
                renamed_count += 1

        # Validate all FBX start with SM_
        for fbx in final_fbx:
            if not fbx.stem.startswith("SM_"):
                print(f"  WARNING: '{fbx.name}' still does not start with SM_ after processing")

        fbx_files = final_fbx
        print(f"Renamed {renamed_count} file(s)")
    print()

    # --- Step 2: Find and validate texture files (TGA + PNG) ---
    print("--- Scanning for texture files ---")
    texture_files = find_files(source_folder, TEXTURE_EXTENSIONS)
    if not texture_files:
        print("WARNING: Hey, there are no textures to import!")
    else:
        print(f"Found {len(texture_files)} texture file(s)")
        all_warnings = []
        for tex in texture_files:
            warnings = validate_texture_name(tex)
            all_warnings.extend(warnings)
            tex_type = classify_texture(tex)
            print(f"  {tex.name} -> Type: {tex_type}")

        if all_warnings:
            print()
            print("TEXTURE WARNINGS:")
            for w in all_warnings:
                print(f"  - {w}")
    print()

    # --- Step 3: Detect physical materials and destination folders ---
    print("--- Detecting Physical Materials ---")
    phys_map = load_phys_material_map()
    if phys_map:
        for fbx in fbx_files:
            pm = detect_phys_material(fbx.stem, phys_map)
            print(f"  {fbx.stem} -> {pm}")
    else:
        print("  Using default: PM_Metal01 (phys_material_map.json not found)")
    print()

    print("--- Detecting Destination Folders ---")
    folder_map = load_destination_folder_map()
    if folder_map:
        for fbx in fbx_files:
            dest = detect_destination_folder(fbx.stem, folder_map)
            print(f"  {fbx.stem} -> Props/{dest}")
    else:
        print("  Using default: Decoration (destination_folder_map.json not found)")
    print()

    # --- Step 4: Generate manifest (includes texture-to-mesh association) ---
    manifest = generate_manifest(source_folder, fbx_files, texture_files, phys_map, folder_map)

    # Log texture associations
    print("--- Texture Associations ---")
    for mesh in manifest["meshes"]:
        base = mesh.get("base_texture", "(none)")
        nrm = mesh.get("nrm_texture", "(none)")
        print(f"  {mesh['stem']}:")
        print(f"    BaseColor -> {base}")
        print(f"    MixMap    -> {nrm}")
    print()

    manifest_path = source_folder / "import_manifest.json"
    if not args.dry_run:
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
        print(f"Manifest written to: {manifest_path}")
    else:
        print("[DRY RUN] Manifest preview:")
        print(json.dumps(manifest, indent=2, ensure_ascii=False))

    print()
    print(f"=== Summary ===")
    print(f"Meshes:   {manifest['mesh_count']}")
    print(f"Textures: {manifest['texture_count']}")
    print(f"Ready for Unreal import.")

    return manifest


if __name__ == "__main__":
    main()
