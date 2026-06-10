from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


RUNNER_CODE = r'''
import importlib.util
import json
import sys
from pathlib import Path

script_path = Path(sys.argv[1])
input_dir = sys.argv[2]
output_dir = sys.argv[3]
config_path = Path(sys.argv[4])

spec = importlib.util.spec_from_file_location("generated_convert", script_path)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)
if not hasattr(module, "convert"):
    raise RuntimeError("convert entrypoint not found")
config = json.loads(config_path.read_text(encoding="utf-8"))
result = module.convert(input_dir, output_dir, config)
Path(output_dir).mkdir(parents=True, exist_ok=True)
(Path(output_dir) / "convert_result.json").write_text(json.dumps(result or {}, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"result": result or {}}, ensure_ascii=False))
'''


def run_local_validation(
    *,
    script_path: Path,
    dataset_path: Path,
    output_dir: Path,
    config: dict[str, Any],
    timeout_seconds: int = 20,
) -> dict[str, Any]:
    if dataset_path.is_file():
        dataset_path = dataset_path.parent
    output_dir.mkdir(parents=True, exist_ok=True)
    runner_path = output_dir / "_runner.py"
    config_path = output_dir / "_config.json"
    runner_path.write_text(RUNNER_CODE, encoding="utf-8")
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")

    started = time.perf_counter()
    try:
        completed = subprocess.run(
            [sys.executable, str(runner_path), str(script_path), str(dataset_path), str(output_dir), str(config_path)],
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            cwd=str(output_dir),
        )
        exit_code = completed.returncode
        stdout = completed.stdout
        stderr = completed.stderr
    except subprocess.TimeoutExpired as exc:
        exit_code = 124
        stdout = exc.stdout if isinstance(exc.stdout, str) else ""
        stderr = (exc.stderr if isinstance(exc.stderr, str) else "") + "\nTimed out."
    duration_ms = int((time.perf_counter() - started) * 1000)
    cleanup_runner_files(runner_path, config_path)
    return {
        "passed": exit_code == 0,
        "stdout": stdout,
        "stderr": stderr,
        "exit_code": exit_code,
        "duration_ms": duration_ms,
        "output_summary": summarize_output(output_dir),
    }


def cleanup_runner_files(*paths: Path) -> None:
    for path in paths:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass
    shutil.rmtree(paths[0].parent / "__pycache__", ignore_errors=True)


def summarize_output(output_dir: Path) -> dict[str, Any]:
    files = [str(path.relative_to(output_dir)).replace("\\", "/") for path in output_dir.rglob("*") if path.is_file()]
    return {"file_count": len(files), "files": sorted(files)[:100]}
