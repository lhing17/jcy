from io import BytesIO
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile


NAV_EDGE_ID = 99914
BACKUP = "config/assets/99914-backup.zip"
WAYPOINTS = "data/hd/objects/waypoint_portals/"
FORTRESS = "data/hd/env/preset/act4/fort/fortress.json"
BORDERS = {f"data/hd/env/preset/act4/mesa/border{i}o.json" for i in range(1, 5)}
TOGGLED = BORDERS | {FORTRESS}


def read_files(root, names):
    return {name: (root / name).read_bytes() if (root / name).is_file() else None
            for name in names}


def _write_file(path, data):
    if data is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        temporary = Path(temp.name)
        try:
            temp.write(data)
            temp.close()
            temporary.replace(path)
        finally:
            temp.close()
            temporary.unlink(missing_ok=True)


def update_files(root, changes, finalize=lambda: None):
    """写入失败时恢复本次已改动的文件。"""
    original = read_files(root, changes)
    updated = []
    try:
        for name, data in changes.items():
            if original[name] != data:
                _write_file(root / name, data)
                updated.append(name)
        finalize()
    except Exception:
        for name in reversed(updated):
            _write_file(root / name, original[name])
        raise


def _pack_backup(original):
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        archive.writestr("files.json", json.dumps(list(original)))
        for name, data in original.items():
            if data is not None:
                archive.writestr(name, data)
    return output.getvalue()


def _load_backup(root):
    with ZipFile(root / BACKUP) as archive:
        entries = set(archive.namelist())
        return {name: archive.read(name) if name in entries else None
                for name in json.loads(archive.read("files.json"))}


def _encode(document):
    return json.dumps(document, ensure_ascii=False, indent=4).encode("utf-8")


def _waypoint_pointer(base, current):
    base["entities"] = [e for e in base["entities"] if e.get("name") != "jcy_entity_pointer"]
    base["entities"].extend(e for e in current["entities"] if e.get("name") == "jcy_entity_pointer")


def _render(name, nav, base, enabled):
    if base is None or not (name.startswith(WAYPOINTS) or name in TOGGLED):
        return nav
    original = json.loads(base)
    dynamic = json.loads(nav)
    if name.startswith(WAYPOINTS):
        root = next(e for e in original["entities"] if e.get("name") == "entity_root")
        nav_root = next(e for e in dynamic["entities"] if e.get("name") == "entity_root")
        root["components"] = [c for c in root["components"] if c.get("name") != "wayfinder_act"]
        root["components"].extend(c for c in nav_root["components"] if c.get("name") == "wayfinder_act")
    elif name in BORDERS:
        original["entities"] = [e for e in original["entities"]
                                if enabled or e.get("name") != "pf_beacon_nextarea"]
        original["entities"].extend(e for e in dynamic["entities"]
                                    if e.get("name", "").startswith("wayfinder_fixed_"))
    elif name == FORTRESS and enabled:
        original["entities"].extend(e for e in dynamic["entities"]
                                    if e.get("name", "").startswith("wayfinder_"))
        for tile_file, entries in dynamic["specialTiles"].items():
            tiles = original.setdefault("specialTiles", {}).setdefault(tile_file, [])
            identifiers = {entry["tileIdentifier"] for entry in entries}
            tiles[:] = [entry for entry in tiles if entry["tileIdentifier"] not in identifiers]
            tiles.extend(entries)
        dependencies = original["dependencies"].setdefault("json", [])
        dependencies.extend(d for d in dynamic["dependencies"]["json"]
                            if "/wayfinder/" in d["path"] and d not in dependencies)
    else:
        return nav
    return _encode(original)


def install(root, package, finalize):
    with ZipFile(package) as archive:
        payload = {name: archive.read(name) for name in archive.namelist()}
    names = sorted(payload.keys() | {name + ".tmp" for name in TOGGLED})
    backup_exists = (root / BACKUP).is_file()
    original = _load_backup(root) if backup_exists else read_files(root, names)
    if set(original) != set(names):
        raise ValueError("寻路素材与备份的文件清单不一致。")
    for name in payload:
        base = original[name]
        if name in TOGGLED and base is None:
            base = original[name + ".tmp"]
        rendered = _render(name, payload[name], base, original[name] is not None)
        if backup_exists and name.startswith(WAYPOINTS) and (root / name).is_file():
            document = json.loads(rendered)
            _waypoint_pointer(document, json.loads((root / name).read_bytes()))
            rendered = _encode(document)
        payload[name] = rendered
    # 先持久化备份。若进程中断，重新应用时仍会使用首次安装前的文件。
    update_files(root, {BACKUP: _pack_backup(original), **payload}, finalize)


def set_environment_option(root, package, name, enabled):
    """切换 JCY 样式，同时保持寻路资源在游戏加载路径上。"""
    original = _load_backup(root)
    disabled = name + ".tmp"
    source, target = (disabled, name) if enabled else (name, disabled)
    if original[target] is None and original[source] is not None:
        original[target], original[source] = original[source], None
    base = original[name] if original[name] is not None else original[disabled]
    with ZipFile(package) as archive:
        rendered = _render(name, archive.read(name), base, enabled)
    update_files(root, {name: rendered, disabled: original[disabled],
                        BACKUP: _pack_backup(original)})


def uninstall(root, finalize):
    original = _load_backup(root)
    for name, data in original.items():
        if data is not None and name.startswith(WAYPOINTS) and (root / name).is_file():
            base = json.loads(data)
            before = base["entities"].copy()
            _waypoint_pointer(base, json.loads((root / name).read_bytes()))
            if base["entities"] != before:
                original[name] = _encode(base)
    update_files(root, {**original, BACKUP: None}, finalize)
