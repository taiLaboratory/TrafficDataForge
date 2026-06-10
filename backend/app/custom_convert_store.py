from __future__ import annotations

import json
import os
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_custom_convert_root() -> Path:
    return Path(os.getenv("CUSTOM_CONVERT_ROOT", Path(__file__).resolve().parents[1] / "workspace" / "custom_convert"))


def tasks_root() -> Path:
    return get_custom_convert_root() / "tasks"


def templates_root() -> Path:
    return get_custom_convert_root() / "templates"


def config_path() -> Path:
    return get_custom_convert_root() / "deepseek_config.json"


def ensure_store() -> None:
    tasks_root().mkdir(parents=True, exist_ok=True)
    templates_root().mkdir(parents=True, exist_ok=True)


def new_task_id() -> str:
    return f"cct_{uuid.uuid4().hex[:12]}"


def new_script_id() -> str:
    return f"script_{uuid.uuid4().hex[:10]}"


def new_template_id() -> str:
    return f"tpl_{uuid.uuid4().hex[:12]}"


def task_dir(task_id: str) -> Path:
    ensure_store()
    path = tasks_root() / task_id
    if not path.exists():
        raise KeyError(task_id)
    return path


def create_task(meta: dict[str, Any]) -> dict[str, Any]:
    ensure_store()
    task_id = new_task_id()
    path = tasks_root() / task_id
    path.mkdir(parents=True)
    (path / "input").mkdir()
    (path / "output").mkdir()
    full_meta = {
        "task_id": task_id,
        "status": "created",
        "created_at": now_iso(),
        "updated_at": now_iso(),
        **meta,
    }
    write_json(path / "task_meta.json", full_meta)
    return full_meta


def read_task_meta(task_id: str) -> dict[str, Any]:
    return read_json(task_dir(task_id) / "task_meta.json")


def update_task_meta(task_id: str, updates: dict[str, Any]) -> dict[str, Any]:
    path = task_dir(task_id) / "task_meta.json"
    meta = read_json(path)
    meta.update(updates)
    meta["updated_at"] = now_iso()
    write_json(path, meta)
    return meta


def task_file(task_id: str, name: str) -> Path:
    return task_dir(task_id) / name


def write_task_json(task_id: str, name: str, payload: dict[str, Any]) -> None:
    write_json(task_file(task_id, name), payload)


def read_task_json(task_id: str, name: str) -> dict[str, Any]:
    path = task_file(task_id, name)
    if not path.exists():
        raise FileNotFoundError(name)
    return read_json(path)


def write_script(task_id: str, code: str) -> Path:
    path = task_file(task_id, "convert_script.py")
    path.write_text(code, encoding="utf-8")
    return path


def read_script(task_id: str) -> str:
    path = task_file(task_id, "convert_script.py")
    if not path.exists():
        raise FileNotFoundError("convert_script.py")
    return path.read_text(encoding="utf-8")


def output_dir(task_id: str) -> Path:
    path = task_dir(task_id) / "output"
    path.mkdir(exist_ok=True)
    return path


def input_dir(task_id: str) -> Path:
    path = task_dir(task_id) / "input"
    path.mkdir(exist_ok=True)
    return path


def reset_task_output(task_id: str) -> Path:
    path = output_dir(task_id)
    shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True, exist_ok=True)
    return path




def template_dir(template_id: str) -> Path:
    ensure_store()
    path = templates_root() / template_id
    if not path.exists():
        raise KeyError(template_id)
    return path


def template_file(template_id: str, name: str) -> Path:
    return template_dir(template_id) / name


def read_template_meta(template_id: str) -> dict[str, Any]:
    return read_json(template_file(template_id, "template_meta.json"))


def template_with_script(template_id: str) -> dict[str, Any]:
    meta = read_template_meta(template_id)
    script_path = template_file(template_id, "convert_script.py")
    meta["generated_script"] = script_path.read_text(encoding="utf-8") if script_path.exists() else ""
    return meta


def update_template_meta(template_id: str, updates: dict[str, Any]) -> dict[str, Any]:
    path = template_file(template_id, "template_meta.json")
    meta = read_json(path)
    generated_script = updates.pop("generated_script", None)
    meta.update({key: value for key, value in updates.items() if value is not None})
    meta["updated_at"] = now_iso()
    write_json(path, meta)
    if generated_script is not None:
        template_file(template_id, "convert_script.py").write_text(str(generated_script), encoding="utf-8")
    return template_with_script(template_id)


def delete_template(template_id: str) -> None:
    path = template_dir(template_id)
    shutil.rmtree(path)


def list_templates() -> list[dict[str, Any]]:
    ensure_store()
    templates: list[dict[str, Any]] = []
    for path in templates_root().iterdir():
        if not path.is_dir():
            continue
        meta_path = path / "template_meta.json"
        if meta_path.exists():
            templates.append(template_with_script(path.name))
    return sorted(templates, key=lambda item: str(item.get("created_at", "")), reverse=True)


def create_template(task_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    ensure_store()
    template_id = new_template_id()
    path = templates_root() / template_id
    path.mkdir(parents=True)
    meta = {
        "template_id": template_id,
        "task_id": task_id,
        "status": "published",
        "created_at": now_iso(),
        **payload,
    }
    write_json(path / "template_meta.json", meta)
    for name in ("convert_plan.json", "validation_report.json"):
        source = task_file(task_id, name)
        if source.exists():
            shutil.copy2(source, path / name)
    script = task_file(task_id, "convert_script.py")
    if script.exists():
        shutil.copy2(script, path / "convert_script.py")
    return meta


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def read_deepseek_config() -> dict[str, Any]:
    path = config_path()
    if not path.exists():
        return {}
    return read_json(path)


def write_deepseek_config(config: dict[str, Any]) -> dict[str, Any]:
    current = read_deepseek_config()
    merged = {**current, **{key: value for key, value in config.items() if value not in (None, "")}}
    write_json(config_path(), merged)
    return merged


def delete_deepseek_config() -> None:
    path = config_path()
    try:
        path.unlink()
    except FileNotFoundError:
        return
