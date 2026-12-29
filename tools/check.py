#!/usr/bin/env python3
"""Checks the pack without a Minecraft client: JSON, references between files, texture sets, lang files.

    tools/check.py                             # what can be proved from the pack alone
    tools/check.py --vanilla ../bedrock-samples  # also what is in neither the pack nor vanilla Minecraft

--vanilla is a clone of https://github.com/Mojang/bedrock-samples. Exits with 1 if there is an error.
"""
import argparse
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMAGES = (".png", ".tga", ".jpg", ".jpeg")
errors, warnings = [], []


def strip_comments(text):
    """Minecraft accepts comments and trailing commas, json.loads doesn't."""
    text = re.sub(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/', lambda m: m[1] or "", text, flags=re.S)
    return re.sub(r'("(?:\\.|[^"\\])*")|,(?=\s*[}\]])', lambda m: m[1] or "", text)


def load(path, report=True):
    def pairs(items):
        keys = [k for k, _ in items]
        for key in sorted({k for k in keys if keys.count(k) > 1}):
            if report:
                warnings.append(f"{path.relative_to(ROOT)}: \"{key}\" is there twice in the same object, only one is used")
        return dict(items)
    try:
        return json.loads(strip_comments(path.read_text(encoding="utf-8-sig")), object_pairs_hook=pairs)
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        if report:
            errors.append(f"{path.relative_to(ROOT)}: invalid JSON, {e}")
        return None


def png_color_type(path):
    with open(path, "rb") as f:
        head = f.read(26)
    return struct.unpack(">B", head[25:26])[0] if head[:4] == b"\x89PNG" else None


class Names:
    """Everything a pack defines and that others can refer to."""

    def __init__(self, root, report):
        self.geometry, self.animations, self.controllers, self.materials = set(), set(), set(), set()
        for path in sorted(root.glob("models/**/*.json")):
            data = load(path, report) or {}
            self.geometry |= {k.split(":")[0] for k in data if k.startswith("geometry.")}
            self.geometry |= {g["description"]["identifier"] for g in data.get("minecraft:geometry", [])}
        for folder, key in (("animations", "animations"), ("animation_controllers", "animation_controllers")):
            for path in sorted(root.glob(f"{folder}/**/*.json")):
                self.animations |= set((load(path, report) or {}).get(key, {}))
        for path in sorted(root.glob("render_controllers/**/*.json")):
            self.controllers |= set((load(path, report) or {}).get("render_controllers", {}))
        for path in sorted(root.glob("materials/*.material")):
            self.materials |= {k.split(":")[0] for k in (load(path, report) or {}).get("materials", {})}


def vanilla_files(repo):
    """Listed with git: a clone without its blobs or a sparse checkout is enough for the textures."""
    out = subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "--name-only", "HEAD", "resource_pack/"],
                         capture_output=True, text=True, check=True).stdout
    return {line.removeprefix("resource_pack/") for line in out.splitlines()}


def vanilla_blocks(repo):
    """The names of textures/terrain_texture.json, which our blocks.json may use too."""
    out = subprocess.run(["git", "-C", str(repo), "show", "HEAD:resource_pack/textures/terrain_texture.json"],
                         capture_output=True, text=True, check=True).stdout
    return set(json.loads(strip_comments(out))["texture_data"])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--vanilla", type=Path)
    args = parser.parse_args()

    files = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts}
    lower = {}
    for name in files:
        lower.setdefault(name.lower(), name)
    vanilla = vanilla_files(args.vanilla) if args.vanilla else set()
    ours = Names(ROOT, True)
    their_blocks = vanilla_blocks(args.vanilla) if args.vanilla else set()
    theirs = Names(args.vanilla / "resource_pack", False) if args.vanilla else None

    def file_ref(where, ref, extensions):
        names = [ref + e for e in extensions] + [ref]
        if any(n in files for n in names) or any(n in vanilla for n in names):
            return
        for n in names:
            if n.lower() in lower:
                errors.append(f"{where}: {ref} is written {lower[n.lower()]} on disk")
                return
        if args.vanilla:
            errors.append(f"{where}: {ref} is in neither the pack nor vanilla")

    def name_ref(where, kind, name):
        if name in getattr(ours, kind) or not theirs:
            return
        # Mojang publishes no material file: an unknown material can't be told from a vanilla one
        if kind != "materials" and name not in getattr(theirs, kind):
            errors.append(f"{where}: {name} is in neither the pack nor vanilla ({kind})")

    # Every other JSON file must at least be readable
    seen = ("models/", "animations/", "animation_controllers/", "render_controllers/")
    data = {n: load(ROOT / n) for n in sorted(files) if n.endswith(".json") and not n.startswith(seen)}

    def textures_of(value):
        if isinstance(value, str):
            yield value
        elif isinstance(value, list):
            for v in value:
                yield from textures_of(v)
        elif isinstance(value, dict):
            for key in ("path", "textures", "variations"):
                if key in value:
                    yield from textures_of(value[key])

    atlas = {}
    for name in ("item", "terrain"):
        path = f"textures/{name}_texture.json"
        atlas[name] = (data.get(path) or {}).get("texture_data", {})
        for key, entry in atlas[name].items():
            for ref in textures_of(entry.get("textures")):
                file_ref(f"{path} ({key})", ref, IMAGES)
    for entry in data.get("textures/flipbook_textures.json") or []:
        file_ref(f"textures/flipbook_textures.json ({entry.get('atlas_tile')})", entry["flipbook_texture"], IMAGES)
        if entry.get("atlas_tile") not in atlas["terrain"]:
            warnings.append(f"textures/flipbook_textures.json: {entry.get('atlas_tile')} isn't in our terrain_texture.json")

    for block, entry in (data.get("blocks.json") or {}).items():
        if isinstance(entry, dict) and block.startswith("histeria:"):
            faces = entry.get("textures", [])
            for key in {faces} if isinstance(faces, str) else set(faces.values() if faces else []):
                if args.vanilla and key not in atlas["terrain"] and key not in their_blocks:
                    warnings.append(f"blocks.json ({block}): {key} is in no terrain_texture.json")

    identifiers = {}
    for name, content in data.items():
        folder = name.split("/")[0]
        if folder not in ("entity", "attachables") or not content:
            continue
        expected = "minecraft:client_entity" if folder == "entity" else "minecraft:attachable"
        if expected not in content:
            warnings.append(f"{name}: no {expected} in it, but {', '.join(k for k in content if k != 'format_version')}")
        for kind in ("minecraft:client_entity", "minecraft:attachable"):
            desc = content.get(kind, {}).get("description")
            if not desc:
                continue
            other = identifiers.setdefault((kind, desc["identifier"]), name)
            if other != name:
                errors.append(f"{name}: {desc['identifier']} is already defined by {other}")
            for ref in desc.get("textures", {}).values():
                file_ref(name, ref, IMAGES)
            for ref in desc.get("geometry", {}).values():
                name_ref(name, "geometry", ref)
            for ref in desc.get("animations", {}).values():
                name_ref(name, "animations", ref)
            for ref in desc.get("render_controllers", []):
                for key in [ref] if isinstance(ref, str) else ref:
                    name_ref(name, "controllers", key)
            known = set(desc.get("animations", {})) | {
                k for c in desc.get("animation_controllers", []) if isinstance(c, dict) for k in c}
            for ref in desc.get("scripts", {}).get("animate", []):
                for key in [ref] if isinstance(ref, str) else ref:
                    if key not in known:
                        errors.append(f"{name}: scripts.animate plays {key}, which isn't in animations")

    for name, content in data.items():
        if name.startswith("particles/") and content:
            texture = content["particle_effect"]["description"].get("basic_render_parameters", {}).get("texture")
            if texture:
                file_ref(name, texture, IMAGES)
        if name.endswith(".texture_set.json") and content:
            layers = content["minecraft:texture_set"]
            folder = name.rsplit("/", 1)[0]
            if "color" not in layers:
                errors.append(f"{name}: no color layer, the client refuses it")
            if "normal" in layers and "heightmap" in layers:
                errors.append(f"{name}: normal and heightmap can't be together")
            for layer, ref in layers.items():
                if not isinstance(ref, str) or ref.startswith("#"):
                    continue
                found = next((f"{folder}/{ref}{e}" for e in IMAGES if f"{folder}/{ref}{e}" in files), None)
                if not found:
                    errors.append(f"{name}: {ref} ({layer}) has to be in the same folder")
                elif layer.endswith("_subsurface") and png_color_type(ROOT / found) not in (6, None):
                    errors.append(f"{found}: a MERS texture must be RGBA (4 channels)")

    sounds = (data.get("sounds/sound_definitions.json") or {}).get("sound_definitions", {})
    for key, entry in sounds.items():
        for sound in entry.get("sounds", []):
            file_ref(f"sounds/sound_definitions.json ({key})", sound if isinstance(sound, str) else sound["name"],
                     (".ogg", ".fsb", ".wav"))

    langs = {}
    for path in sorted((ROOT / "texts").glob("*.lang")):
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        langs[path.name] = {l.split("=", 1)[0].strip() for l in lines if "=" in l and not l.startswith("##")}
    every = set().union(*langs.values())
    for name, keys in langs.items():
        same = {k.lower(): k for k in keys}
        for key in sorted(every - keys):
            if key.lower() not in same:
                warnings.append(f"texts/{name}: {key} is missing")
        for key in sorted(k for k in keys if re.match(r"(item|tile|entity)\.Histeria:", k)):
            errors.append(f"texts/{name}: {key} has a capital H, the server asks for histeria:")

    manifest = data.get("manifest.json") or {}
    for module in manifest.get("modules", []):
        if module["version"] != manifest["header"]["version"]:
            errors.append("manifest.json: the version of the module isn't the one of the header")

    for line in warnings:
        print("warning:", line)
    for line in errors:
        print("ERROR:", line)
    print(f"{len(errors)} errors, {len(warnings)} warnings" + ("" if args.vanilla else " (more is checked with --vanilla)"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
