# Unreal Mesh Importer

A batch-import tool for Unreal Engine 5.4 that automates the import of FBX meshes and textures (TGA, PNG), enforces naming conventions, detects physical materials, and assembles Material Instances with automatic texture assignment.

## Key Features

- **Batch Preparation**: Scans source folders, renames files to `SM_` convention, and validates texture names.
- **Smart Destination Routing**: Automatically routes assets to 20 different categories (Box, Container, Lighting, etc.) based on asset names.
- **Physical Material Detection**: Automatically assigns the correct Physical Material (PM_) using keyword matching against asset names.
- **Smart Texture Association**: Logically pairs textures with meshes even when names don't perfectly match using fuzzy word matching.
- **PNG & TGA Support**: Full support for both `.tga` and `.png` texture formats.
- **Automated Material Assembly**: Creates Material Instances (MI_), connects BaseColor and MixMap textures, and assigns them to the mesh automatically.
- **Material Slot Cleanup**: Automatically cleans up extra material slots on meshes, keeping only the primary slot.

## Workflow

1.  **Prepare**: Run the preparation script to scan assets and generate an import manifest.
2.  **Generate**: Produce a self-contained Unreal Python script from the manifest.
3.  **Execute**: Run the script inside Unreal Engine to perform the import and assembly.

## Asset Naming Conventions

| Type | Prefix | Suffix | Example |
| :--- | :--- | :--- | :--- |
| **Static Mesh** | `SM_` | | `SM_Prop_Name.fbx` |
| **BaseColor Texture** | `T_` | `_D` | `T_Prop_Name_D.png` |
| **MixMap Texture** | `T_` | `_NRM` | `T_Prop_Name_NRM.png` |
| **Material Instance** | `MI_` | | `MI_Prop_Name` |

## More Information

For detailed technical implementation and setup instructions, see the [SKILL.md](file:///C:/Users/oscar/AppData/Roaming/LobsterAI/SKILLs/unreal-mesh-importer/SKILL.md) file.
