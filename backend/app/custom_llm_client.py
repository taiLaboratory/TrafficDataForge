from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import httpx

from app.custom_convert_store import read_deepseek_config


class DeepSeekConfigError(RuntimeError):
    pass


class DeepSeekResponseError(RuntimeError):
    pass


def prompts_root() -> Path:
    return Path(__file__).resolve().parents[1] / "prompts"


def read_prompt(name: str) -> str:
    return (prompts_root() / name).read_text(encoding="utf-8")


class DeepSeekClient:
    def __init__(self) -> None:
        stored = read_deepseek_config()
        self.api_key = (os.getenv("DEEPSEEK_API_KEY") or str(stored.get("api_key", ""))).strip()
        self.base_url = (os.getenv("DEEPSEEK_BASE_URL") or str(stored.get("base_url", "https://api.deepseek.com"))).rstrip("/")
        self.model = os.getenv("DEEPSEEK_MODEL") or str(stored.get("model", "deepseek-v4-flash"))

    def ensure_configured(self) -> None:
        if not self.api_key:
            raise DeepSeekConfigError("DEEPSEEK_API_KEY is not configured.")

    def chat(self, messages: list[dict[str, str]], *, json_mode: bool = False) -> str:
        self.ensure_configured()
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.1,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        response = httpx.post(
            f"{self.base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=90,
        )
        if response.status_code >= 400:
            raise DeepSeekResponseError(f"DeepSeek API failed: {response.status_code} {response.text[:500]}")
        body = response.json()
        try:
            return str(body["choices"][0]["message"]["content"]).strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise DeepSeekResponseError("DeepSeek response does not contain message content.") from exc

    def test_connection(self) -> dict[str, Any]:
        content = self.chat(
            [
                {"role": "system", "content": "You are a connectivity test assistant."},
                {"role": "user", "content": "Reply with exactly: pong"},
            ]
        )
        return {
            "ok": content.strip().lower().startswith("pong"),
            "reply": content,
            "model": self.model,
            "base_url": self.base_url,
        }

    def generate_convert_plan(
        self,
        sample_summary: dict[str, Any],
        user_requirement: str,
        target_format: str,
    ) -> dict[str, Any]:
        prompt = read_prompt("generate_plan.md")
        content = self.chat(
            [
                {"role": "system", "content": prompt},
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "sample_summary": sample_summary,
                            "user_requirement": user_requirement,
                            "target_format": target_format,
                        },
                        ensure_ascii=False,
                    ),
                },
            ],
            json_mode=True,
        )
        try:
            return json.loads(content)
        except json.JSONDecodeError as exc:
            raise DeepSeekResponseError("DeepSeek plan response is not valid JSON.") from exc

    def generate_convert_code(self, sample_summary: dict[str, Any], convert_plan: dict[str, Any]) -> str:
        prompt = read_prompt("generate_code.md")
        return strip_markdown_fence(self.chat([
            {"role": "system", "content": prompt},
            {"role": "user", "content": json.dumps({"sample_summary": sample_summary, "convert_plan": convert_plan}, ensure_ascii=False)},
        ]))

    def repair_convert_code(self, code: str, error_log: str, validation_report: dict[str, Any]) -> str:
        prompt = read_prompt("repair_code.md")
        return strip_markdown_fence(self.chat([
            {"role": "system", "content": prompt},
            {"role": "user", "content": json.dumps({"code": code, "error_log": error_log, "validation_report": validation_report}, ensure_ascii=False)},
        ]))


def strip_markdown_fence(code: str) -> str:
    cleaned = code.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned
