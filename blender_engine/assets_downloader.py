import os, json, urllib.request, urllib.parse, zipfile
from pathlib import Path

CACHE_DIR = Path("assets_cache")
HEADERS = {"User-Agent": "PipsFilesFactory/1.0 (https://github.com/shorts-factory; blender-3d-shorts)"}

def _get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))

def _download(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 1000:
        return dest
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
        f.write(r.read())
    return dest

def fetch_polyhaven_hdri(asset_id: str, res: str = "1k") -> Path:
    """Download CC0 HDRI from Poly Haven (no API key needed)."""
    files = _get_json(f"https://api.polyhaven.com/files/{asset_id}")
    hdri_url = files["hdri"][res]["hdr"]["url"]
    return _download(hdri_url, CACHE_DIR / "hdris" / f"{asset_id}_{res}.hdr")

def fetch_polyhaven_model(asset_id: str, res: str = "1k") -> Path:
    """Download CC0 glTF 3D model + bundled textures from Poly Haven."""
    files = _get_json(f"https://api.polyhaven.com/files/{asset_id}")
    gltf_info = files["gltf"][res]["gltf"]
    model_dir = CACHE_DIR / "models" / asset_id
    main_file = _download(gltf_info["url"], model_dir / f"{asset_id}.gltf")
    for rel_path, dep in gltf_info.get("include", {}).items():
        _download(dep["url"], model_dir / rel_path)
    return main_file

def fetch_ambientcg_material(query: str, res: str = "1K-JPG") -> Path:
    """Search and download a CC0 PBR texture zip from ambientCG."""
    q = urllib.parse.quote(query)
    data = _get_json(f"https://ambientcg.com/api/v2/full_json?type=Material&limit=3&q={q}&include=downloadData")
    for asset in data.get("foundAssets", []):
        aid = asset["assetId"]
        downloads = asset.get("downloadFolders", {}).get("default", {}).get("downloadFiletypeCategories", {}).get("zip", {}).get("downloads", [])
        for d in downloads:
            if res in d.get("attribute", ""):
                out_dir = CACHE_DIR / "materials" / aid
                if out_dir.exists() and any(out_dir.glob("*.jpg")):
                    return out_dir
                zip_path = _download(d["downloadLink"], CACHE_DIR / "materials" / f"{aid}.zip")
                out_dir.mkdir(parents=True, exist_ok=True)
                with zipfile.ZipFile(zip_path, "r") as z:
                    z.extractall(out_dir)
                zip_path.unlink(missing_ok=True)
                return out_dir
    raise RuntimeError(f"No ambientCG material found for query: {query}")

def import_glb_normalized(filepath: str, name: str, location=(0, 0, 0), target_height: float = 1.5, rot_z_deg: float = 0.0, stylize_roughness: float = 0.72):
    """Import a GLB/GLTF into Blender, normalize height in meters, ground base at Z=0, and harmonize matte stylized look."""
    import bpy, math
    from mathutils import Vector

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(filepath))
    imported = [o for o in bpy.data.objects if o not in before]
    if not imported:
        return None

    parent = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(parent)
    for o in imported:
        if o.parent is None:
            o.parent = parent

    bpy.context.view_layer.update()
    meshes = [o for o in imported if o.type == "MESH"]
    if meshes:
        min_z, max_z = float("inf"), float("-inf")
        for m in meshes:
            for corner in m.bound_box:
                wc = m.matrix_world @ Vector(corner)
                min_z = min(min_z, wc.z)
                max_z = max(max_z, wc.z)
        h = max(max_z - min_z, 1e-4)
        scale = target_height / h
        parent.scale = (scale, scale, scale)
        bpy.context.view_layer.update()
        parent.location = (location[0], location[1], location[2] - min_z * scale)
        parent.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))

        for m in meshes:
            for mat in m.data.materials:
                if mat and mat.use_nodes:
                    for n in mat.node_tree.nodes:
                        if n.type == "BSDF_PRINCIPLED":
                            if not n.inputs["Roughness"].is_linked:
                                n.inputs["Roughness"].default_value = max(n.inputs["Roughness"].default_value, stylize_roughness)
    return parent
