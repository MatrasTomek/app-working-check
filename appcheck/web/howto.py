"""Moduł Działanie: opisy projektów z lokalnego pliku how-apps-works.md (gdzie stoją, jak się komunikują).

Plik jest poza gitem (repo jest publiczne). Prosty podzbiór markdownu zamieniany na bloki JSON,
które frontend składa wyłącznie przez createElement / textContent — żadnego HTML-a z pliku.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Callable

from fastapi import APIRouter

from appcheck.web.projects import safe_url
from appcheck.web.settings import Settings

MAX_BYTES = 256 * 1024

_INLINE = re.compile(r"`([^`]+)`|\[([^\]]+)\]\(([^)\s]+)\)")
_BULLET = re.compile(r"^\s*[-*]\s+(.*)$")
_NUMBERED = re.compile(r"^\s*\d+[.)]\s+(.*)$")
_HEADING = re.compile(r"^(#{1,6})(?:\s+(.*))?$")


def _inline(text: str) -> list[dict]:
    parts: list[dict] = []

    def add_text(t: str) -> None:
        if not t:
            return
        if parts and set(parts[-1]) == {"text"}:
            parts[-1]["text"] += t
        else:
            parts.append({"text": t})

    pos = 0
    for m in _INLINE.finditer(text):
        add_text(text[pos:m.start()])
        if m.group(1) is not None:
            parts.append({"code": m.group(1)})
        else:
            href = safe_url(m.group(3))
            if href:
                parts.append({"text": m.group(2), "href": href})
            else:
                add_text(m.group(2))
        pos = m.end()
    add_text(text[pos:])
    return parts


def parse_howto(text: str) -> list[dict]:
    projects: list[dict] = []
    summary: list[list[dict]] | None = None  # linie "> …" — podsumowanie na zwiniętej karcie
    blocks: list[dict] | None = None  # bloki bieżącego projektu; None — przed pierwszym "## "
    para: list[str] = []
    items: list[str] = []
    ordered = False
    code: list[str] | None = None

    def flush() -> None:
        nonlocal para, items
        if blocks is not None:
            if para:
                blocks.append({"type": "paragraph", "parts": _inline(" ".join(para))})
            if items:
                blocks.append({"type": "list", "ordered": ordered, "items": [_inline(i) for i in items]})
        para, items = [], []

    for raw in text.splitlines():
        line = raw.rstrip()
        if code is not None:
            if line.strip().startswith("```"):
                if blocks is not None:
                    blocks.append({"type": "code", "text": "\n".join(code)})
                code = None
            else:
                code.append(line)
            continue
        stripped = line.strip()
        if stripped.startswith("```"):
            flush()
            code = []
        elif not stripped:
            flush()
        elif (hm := _HEADING.match(line)) and (hm.group(2) or "").strip():
            # nagłówek tylko z "# " i niepustą treścią — "#1 priorytet" czy "##B" to zwykły tekst
            flush()
            level, heading = len(hm.group(1)), hm.group(2).strip()
            if level == 2:
                blocks, summary = [], []
                projects.append({"name": heading, "summary": summary, "blocks": blocks})
            elif level >= 3 and blocks is not None:
                blocks.append({"type": "heading", "text": heading})
        elif stripped.startswith(">"):
            flush()
            if summary is not None and (quoted := stripped[1:].strip()):
                summary.append(_inline(quoted))
        elif (m := _BULLET.match(line)) or (n := _NUMBERED.match(line)):
            is_ordered = m is None
            if para or (items and ordered != is_ordered):
                flush()
            ordered = is_ordered
            items.append((m or n).group(1).strip())
        elif items and line[:1].isspace():
            items[-1] += " " + stripped
        else:
            if items:
                flush()
            para.append(stripped)
    if code is not None and blocks is not None:
        blocks.append({"type": "code", "text": "\n".join(code)})
    flush()
    return projects


def load_howto(path: Path, mask: Callable[[str], str]) -> dict:
    """Czyta plik przy każdym wywołaniu — poprawki widać bez restartu dashboardu."""
    def fail(message: str) -> dict:
        return {"projects": [], "missing": False, "error": message}

    try:
        if path.stat().st_size > MAX_BYTES:
            return fail(f"Plik {path.name} jest za duży (maks. {MAX_BYTES // 1024} KiB)")
        text = path.read_bytes().decode("utf-8-sig")
    except FileNotFoundError:
        return {"projects": [], "missing": True, "error": None}
    except UnicodeDecodeError:
        return fail(f"Plik {path.name} musi być zapisany w UTF-8")
    except OSError:
        return fail(f"Nie można odczytać pliku {path.name}")
    return {"projects": parse_howto(mask(text)), "missing": False, "error": None}


def make_router(settings: Settings, mask: Callable[[str], str]) -> APIRouter:
    router = APIRouter()

    @router.get("/api/howto")
    def howto() -> dict:
        return load_howto(settings.howto_path, mask)

    return router
