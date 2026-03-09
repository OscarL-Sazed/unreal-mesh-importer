# unreal_create_materials.py - Create Material Instances in Unreal Engine 5.4
#
# This script runs INSIDE Unreal Editor Python environment.
# Execute via: Tools > Execute Python Script, or Unreal Python console.
#
# Steps implemented:
#   13. Create Material Instance in the Material sub-folder
#   14. Name it MI_ (same name as mesh, replacing SM_ with MI_)
#   15. Assign parent material M_PBR_Base (error if not found)
#   16. Toggle on tBaseMap and tMixMap (static switch parameters)
#   17. Assign Base texture (_D) to tBaseMap
#   18. Assign MixMap texture (_NRM) to tMixMap
#   19. Assign Physical Material PM_Metal01
#   20. Assign MI to the imported mesh, clean up extra material slots
#
# Set MANIFEST_PATH, UNREAL_DEST_FOLDER, PARENT_MATERIAL_PATH, and
# PHYS_MATERIAL_PATH before running.

import unreal
import json
import os

# ---- Configuration ----
if "MANIFEST_PATH" not in dir():
    MANIFEST_PATH = ""
if "UNREAL_DEST_FOLDER" not in dir():
    UNREAL_DEST_FOLDER = ""
if "PARENT_MATERIAL_PATH" not in dir():
    PARENT_MATERIAL_PATH = ""
if "PHYS_MATERIAL_PATH" not in dir():
    PHYS_MATERIAL_PATH = ""


def load_manifest(manifest_path):
    if not manifest_path or not os.path.isfile(manifest_path):
        unreal.log_error("Manifest not found at: {}".format(manifest_path))
        return None
    with open(manifest_path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Step 15: Find parent material M_PBR_Base
# ---------------------------------------------------------------------------
def find_parent_material(parent_path):
    if parent_path:
        asset = unreal.EditorAssetLibrary.load_asset(parent_path)
        if asset:
            unreal.log("Found parent material at: {}".format(parent_path))
            return asset

    common_paths = [
        "/Engine/Scenes/Prop/Content/Common/Materials/M_PBR_Base",
        "/Game/Materials/M_PBR_Base",
        "/Game/Materials/Master/M_PBR_Base",
        "/Game/Materials/Base/M_PBR_Base",
        "/Game/Common/Materials/M_PBR_Base",
        "/Game/Content/Common/Materials/M_PBR_Base",
        "/Engine/Materials/M_PBR_Base",
        "/Game/Materials/PBR_BASE",
        "/Engine/Materials/PBR_BASE",
    ]
    for path in common_paths:
        if path == parent_path:
            continue
        asset = unreal.EditorAssetLibrary.load_asset(path)
        if asset:
            unreal.log("Found parent material at: {}".format(path))
            return asset

    unreal.log("Searching Asset Registry for M_PBR_Base...")
    asset_registry = unreal.AssetRegistryHelpers.get_asset_registry()
    ar_filter = unreal.ARFilter()
    ar_filter.class_names = ["Material", "MaterialInstanceConstant"]
    all_assets = asset_registry.get_assets(ar_filter)
    for asset_data in all_assets:
        asset_name = str(asset_data.asset_name)
        if asset_name.upper() in ("M_PBR_BASE", "PBR_BASE"):
            asset = unreal.EditorAssetLibrary.load_asset(str(asset_data.package_name))
            if asset:
                unreal.log("Found parent material via Asset Registry: {}".format(asset_data.package_name))
                return asset

    unreal.log_error("Hey, Parent Material cannot be found")
    return None


# ---------------------------------------------------------------------------
# Step 19: Find Physical Material by name (supports per-asset lookup)
# ---------------------------------------------------------------------------
_phys_material_cache = {}

def find_phys_material(phys_name):
    # phys_name is e.g. "PM_Metal01", "PM_Wood01", "PM_Stone", etc.
    if not phys_name:
        return None

    # Check cache first
    if phys_name in _phys_material_cache:
        return _phys_material_cache[phys_name]

    # 1. Try common base paths with the given name
    common_bases = [
        "/Engine/Scenes/Prop/Content/Common/PhysicalMaterials",
        "/Game/PhysicalMaterials",
        "/Game/Materials/PhysicalMaterials",
        "/Game/Common/PhysicalMaterials",
        "/Game/Content/Common/PhysicalMaterials",
        "/Engine/PhysicalMaterials",
    ]
    for base in common_bases:
        path = "{}/{}".format(base, phys_name)
        asset = unreal.EditorAssetLibrary.load_asset(path)
        if asset:
            unreal.log("  Found Physical Material at: {}".format(path))
            _phys_material_cache[phys_name] = asset
            return asset

    # 2. Search Asset Registry by name
    unreal.log("  Searching Asset Registry for {}...".format(phys_name))
    asset_registry = unreal.AssetRegistryHelpers.get_asset_registry()
    ar_filter = unreal.ARFilter()
    ar_filter.class_names = ["PhysicalMaterial"]
    all_assets = asset_registry.get_assets(ar_filter)
    for asset_data in all_assets:
        asset_name = str(asset_data.asset_name)
        if asset_name.upper() == phys_name.upper():
            asset = unreal.EditorAssetLibrary.load_asset(str(asset_data.package_name))
            if asset:
                unreal.log("  Found Physical Material via Asset Registry: {}".format(asset_data.package_name))
                _phys_material_cache[phys_name] = asset
                return asset

    unreal.log_warning("  Physical Material {} not found. Skipping.".format(phys_name))
    _phys_material_cache[phys_name] = None
    return None


# ---------------------------------------------------------------------------
# Steps 16-18: Find texture in Texture folder
# ---------------------------------------------------------------------------
def find_texture(texture_folder, mesh_stem, suffix, manifest_tex_stem=None):
    # Priority 1: Use pre-associated texture stem from manifest
    if manifest_tex_stem:
        tex_path = "{}/{}".format(texture_folder, manifest_tex_stem)
        asset = unreal.EditorAssetLibrary.load_asset(tex_path)
        if asset:
            unreal.log("  Found texture (manifest): {}".format(tex_path))
            return asset

    # Priority 2: Exact name pattern match
    base_name = mesh_stem
    if base_name.startswith("SM_"):
        base_name = base_name[3:]

    patterns = [
        "T_{}_{}".format(base_name, suffix),
        "T_{}{}".format(base_name, suffix),
    ]
    for pattern in patterns:
        texture_path = "{}/{}".format(texture_folder, pattern)
        asset = unreal.EditorAssetLibrary.load_asset(texture_path)
        if asset:
            unreal.log("  Found texture: {}".format(texture_path))
            return asset

    # Priority 3: Scan folder for partial name match
    if unreal.EditorAssetLibrary.does_directory_exist(texture_folder):
        assets_in_folder = unreal.EditorAssetLibrary.list_assets(texture_folder, recursive=False)
        for asset_path in assets_in_folder:
            asset_name = str(asset_path).split("/")[-1].split(".")[0]
            if base_name.lower() in asset_name.lower() and asset_name.upper().endswith("_{}".format(suffix.upper())):
                asset = unreal.EditorAssetLibrary.load_asset(asset_path)
                if asset:
                    unreal.log("  Found texture (scan match): {}".format(asset_path))
                    return asset

    unreal.log_warning("  Texture not found for {} with suffix _{}".format(mesh_stem, suffix))
    return None


# ---------------------------------------------------------------------------
# Step 16 helper: Toggle static switch parameters on a Material Instance
# ---------------------------------------------------------------------------
def set_static_switch(mi_asset, param_name, value):
    # In UE 5.4, static switch parameters are toggled via
    # MaterialEditingLibrary.set_material_instance_static_switch_parameter_value
    # If that API is not available, fall back to editing the StaticParameterSet directly.
    try:
        unreal.MaterialEditingLibrary.set_material_instance_static_switch_parameter_value(
            mi_asset, param_name, value
        )
        unreal.log("  Static switch '{}' set to {}".format(param_name, value))
        return True
    except Exception as e:
        unreal.log_warning("  set_material_instance_static_switch_parameter_value failed for '{}': {}".format(param_name, e))

    # Fallback: manipulate StaticParametersOverrides / StaticParameterSet directly
    try:
        # UE 5.4 uses static_parameters_override
        sp_set = mi_asset.get_editor_property("static_parameters_override")
        if sp_set is None:
            sp_set = mi_asset.get_editor_property("static_parameter_set")

        if sp_set is not None:
            switch_params = sp_set.get_editor_property("static_switch_parameters")
            found = False
            for param in switch_params:
                p_info = param.get_editor_property("parameter_info")
                p_name = str(p_info.get_editor_property("name"))
                if p_name == param_name:
                    param.set_editor_property("value", value)
                    p_info.set_editor_property("b_override", True)
                    found = True
                    unreal.log("  Static switch '{}' set to {} (via StaticParameterSet)".format(param_name, value))
                    break

            if not found:
                # Add new switch parameter entry
                new_param = unreal.StaticSwitchParameter()
                new_info = new_param.get_editor_property("parameter_info")
                new_info.set_editor_property("name", param_name)
                new_info.set_editor_property("b_override", True)
                new_param.set_editor_property("value", value)
                switch_params.append(new_param)
                unreal.log("  Static switch '{}' added and set to {} (via StaticParameterSet)".format(param_name, value))

            mi_asset.update_static_permission_mask()
            return True
    except Exception as e2:
        unreal.log_warning("  Fallback StaticParameterSet also failed for '{}': {}".format(param_name, e2))

    # Last resort: try scalar parameter (some materials use scalar 0/1 as toggles)
    try:
        unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(
            mi_asset, param_name, 1.0 if value else 0.0
        )
        unreal.log("  Fallback: set scalar '{}' to {}".format(param_name, 1.0 if value else 0.0))
        return True
    except Exception as e3:
        unreal.log_warning("  Scalar fallback also failed for '{}': {}".format(param_name, e3))

    return False


# ---------------------------------------------------------------------------
# Steps 13-19: Create Material Instance and configure it
# ---------------------------------------------------------------------------
def create_material_instance(mesh_stem, material_folder, texture_folder, parent_material, phys_material, base_tex_stem=None, nrm_tex_stem=None):
    if mesh_stem.startswith("SM_"):
        mi_name = "MI_" + mesh_stem[3:]
    else:
        mi_name = "MI_" + mesh_stem

    mi_path = material_folder + "/" + mi_name

    # Check if already exists
    if unreal.EditorAssetLibrary.does_asset_exist(mi_path):
        unreal.log("  Material Instance already exists: {}, loading.".format(mi_path))
        mi_asset = unreal.EditorAssetLibrary.load_asset(mi_path)
        return mi_asset

    # Step 13: Create Material Instance
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    mi_factory = unreal.MaterialInstanceConstantFactoryNew()
    mi_asset = asset_tools.create_asset(
        mi_name,
        material_folder,
        unreal.MaterialInstanceConstant,
        mi_factory,
    )
    if not mi_asset:
        unreal.log_error("  Failed to create Material Instance: {}".format(mi_name))
        return None

    # Step 15: Assign parent material
    mi_asset.set_editor_property("parent", parent_material)
    unreal.log("  Created: {} | Parent: {}".format(mi_path, parent_material.get_name()))

    # Step 16: Toggle on tBaseMap and tMixMap (static switch parameters)
    set_static_switch(mi_asset, "tBaseMap", True)
    set_static_switch(mi_asset, "tMixMap", True)

    # Step 17: Assign Base texture (_D) to tBaseMap
    base_tex = find_texture(texture_folder, mesh_stem, "D", base_tex_stem)
    if base_tex:
        unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(
            mi_asset, "tBaseMap", base_tex
        )
        unreal.log("  Assigned _D texture to tBaseMap")

    # Step 18: Assign MixMap texture (_NRM) to tMixMap
    nrm_tex = find_texture(texture_folder, mesh_stem, "NRM", nrm_tex_stem)
    if nrm_tex:
        unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(
            mi_asset, "tMixMap", nrm_tex
        )
        unreal.log("  Assigned _NRM texture to tMixMap")

    # Step 19: Assign Physical Material
    if phys_material:
        mi_asset.set_editor_property("phys_material", phys_material)
        unreal.log("  Assigned Physical Material: {}".format(phys_material.get_name()))

    # Save
    unreal.EditorAssetLibrary.save_asset(mi_path)
    unreal.log("  Saved: {}".format(mi_path))

    return mi_asset


# ---------------------------------------------------------------------------
# Step 20: Assign MI to mesh and clean up extra material slots
# ---------------------------------------------------------------------------
def assign_material_to_mesh(mesh_path, mi_asset):
    mesh_asset = unreal.EditorAssetLibrary.load_asset(mesh_path)
    if not mesh_asset:
        unreal.log_warning("  Could not load mesh: {}".format(mesh_path))
        return False

    if not isinstance(mesh_asset, unreal.StaticMesh):
        unreal.log_warning("  Asset is not a StaticMesh: {}".format(mesh_path))
        return False

    # Get current static_materials array
    static_mats = mesh_asset.get_editor_property("static_materials")
    num_slots = len(static_mats) if static_mats else 0
    unreal.log("  Mesh has {} material slot(s)".format(num_slots))

    if num_slots == 0:
        unreal.log_warning("  Mesh has no material slots!")
        return False

    # Build a new static_materials array with ONLY one entry: our MI
    new_mat_entry = unreal.StaticMaterial()
    new_mat_entry.set_editor_property("material_interface", mi_asset)
    # Preserve the slot name from original slot 0 if available
    if static_mats and len(static_mats) > 0:
        orig_slot_name = static_mats[0].get_editor_property("material_slot_name")
        new_mat_entry.set_editor_property("material_slot_name", orig_slot_name)

    # Replace the entire array with just our one entry
    mesh_asset.set_editor_property("static_materials", [new_mat_entry])

    final_count = len(mesh_asset.get_editor_property("static_materials"))
    unreal.log("  Assigned {} to slot 0. Material slots: {} -> {}".format(
        mi_asset.get_name(), num_slots, final_count
    ))

    if num_slots > 1:
        unreal.log("  Removed {} extra material slot(s)".format(num_slots - 1))

    # Save mesh
    unreal.EditorAssetLibrary.save_asset(mesh_path)
    unreal.log("  Saved mesh: {}".format(mesh_path))

    return True


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    if not MANIFEST_PATH:
        unreal.log_error("MANIFEST_PATH is not set.")
        return
    if not UNREAL_DEST_FOLDER:
        unreal.log_error("UNREAL_DEST_FOLDER is not set.")
        return

    manifest = load_manifest(MANIFEST_PATH)
    if manifest is None:
        return

    base_dest = UNREAL_DEST_FOLDER.rstrip("/")

    parent_path = PARENT_MATERIAL_PATH if PARENT_MATERIAL_PATH else "/Engine/Scenes/Prop/Content/Common/Materials/M_PBR_Base"
    parent_material = find_parent_material(parent_path)
    if not parent_material:
        return

    # Default phys material (used if manifest doesn't specify per-asset)
    default_phys_name = "PM_Metal01"
    if PHYS_MATERIAL_PATH:
        # Extract the name from the path (last segment)
        default_phys_name = PHYS_MATERIAL_PATH.rstrip("/").split("/")[-1]

    unreal.log("=== Unreal Mesh Importer - Material Creation (Steps 13-20) ===")
    unreal.log("Base destination: {}".format(base_dest))
    unreal.log("Parent material: {}".format(parent_material.get_name()))
    unreal.log("Default physical material: {}".format(default_phys_name))

    meshes = manifest.get("meshes", [])
    if not meshes:
        unreal.log_warning("No meshes in manifest, nothing to create materials for.")
        return

    success_count = 0
    for mesh_info in meshes:
        mesh_stem = os.path.splitext(mesh_info["filename"])[0]
        mi_name = "MI_" + mesh_stem[3:] if mesh_stem.startswith("SM_") else "MI_" + mesh_stem

        # Per-mesh destination subfolder
        subfolder = mesh_info.get("dest_subfolder", "")
        if subfolder:
            asset_base = "{}/{}".format(base_dest, subfolder)
        else:
            asset_base = base_dest
        material_folder = asset_base + "/Material"
        texture_folder = asset_base + "/Texture"
        mesh_folder = asset_base + "/Mesh"

        # Step 19: Get per-asset phys material from manifest, or use default
        phys_name = mesh_info.get("phys_material", default_phys_name)
        # Get pre-associated texture stems from manifest
        base_tex_stem = mesh_info.get("base_texture", None)
        nrm_tex_stem = mesh_info.get("nrm_texture", None)
        unreal.log("--- Processing: {} -> {} (Dest: {}, PhysMat: {}) ---".format(mesh_stem, mi_name, asset_base, phys_name))
        if base_tex_stem:
            unreal.log("  Pre-associated BaseColor: {}".format(base_tex_stem))
        if nrm_tex_stem:
            unreal.log("  Pre-associated MixMap: {}".format(nrm_tex_stem))
        phys_material = find_phys_material(phys_name)

        mi_asset = create_material_instance(
            mesh_stem, material_folder, texture_folder, parent_material, phys_material,
            base_tex_stem, nrm_tex_stem
        )
        if not mi_asset:
            continue

        mesh_path = "{}/{}".format(mesh_folder, mesh_stem)
        unreal.log("  Assigning MI to mesh: {}".format(mesh_path))
        assign_material_to_mesh(mesh_path, mi_asset)

        success_count += 1

    unreal.log("=== Material creation & assignment complete: {}/{} ===".format(success_count, len(meshes)))


# Auto-execute
main()
