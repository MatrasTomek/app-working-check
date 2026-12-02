# DA-14: Zakładka „Działanie aplikacji” — plan implementacji

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Nowa zakładka dashboardu „Działanie”, która pokazuje opis każdego projektu (gdzie stoi, jak się komunikuje) z lokalnego pliku `how-apps-works.md`.

**Architecture:** Moduł `appcheck/web/howto.py` czyta plik przy każdym żądaniu, parsuje prosty podzbiór markdownu na bloki JSON (sekcja `##` = projekt) i udostępnia je pod `GET /api/howto`. `app.js` składa karty wyłącznie przez `h()` (createElement/textContent).

**Tech Stack:** Python 3, FastAPI, pytest, Playwright (testy przeglądarkowe), vanilla JS.

**Spec:** `docs/superpowers/specs/2026-12-02-how-apps-works-design.md`

## Global Constraints

- Treść opisów nie trafia do gita: `/how-apps-works.md` w `.gitignore`; w repo tylko `how-apps-works.example.md` z fikcyjnym projektem.
- Frontend: zero `innerHTML` (pilnuje `test_frontend_never_uses_innerhtml`), wszystko przez `h()`.
- Bez nowych zależności w `requirements.txt`.
- Cały tekst z pliku przechodzi przez `mask()`; `href` tylko http(s) (`safe_url` z `appcheck/web/projects.py`).
- Limit pliku: `MAX_BYTES = 256 * 1024`.
- Gałąź `DA-14-how-apps-works`, commity z prefiksem `DA-14:`, komunikaty i teksty UI po polsku.
- Pełne testy: przed uruchomieniem `pytest` całości sprawdź `pgrep -af "jest|playwright|nx e2e|vitest"` (CLAUDE.md); pojedyncze pliki — od razu.

## Review Focus

- Plik zapisany w Notatniku z BOM-em UTF-8 → pierwsza sekcja nadal rozpoznana (czytać `utf-8-sig`). Test w Task 2.
- Końce linii CRLF (Windows) → brak `\r` w tekstach bloków. Test w Task 1.
- Plik nie w UTF-8 (np. cp1250) → komunikat błędu w odpowiedzi, nie 500. Test w Task 2.
- Niezamknięty blok ``` → reszta sekcji jako kod, bez wyjątku; `## ` wewnątrz kodu nie zaczyna nowego projektu. Test w Task 1.
- Zepsuty link `[a](` lub link `javascript:` / `data:` → zwykły tekst, bez `href`. Test w Task 1.

---

### Task 1: Parser markdownu na bloki

**Files:**
- Create: `appcheck/web/howto.py`
- Test: `tests/web/test_howto.py`

**Interfaces:**
- Produces:
  - `parse_howto(text: str) -> list[dict]` — lista projektów `{"name": str, "blocks": list[Block]}` w kolejności z pliku.
  - Block: `{"type": "heading", "text": str}` (`###` i głębsze) | `{"type": "paragraph", "parts": list[Part]}` | `{"type": "list", "ordered": bool, "items": list[list[Part]]}` | `{"type": "code", "text": str}`.
  - Part: `{"text": str}` | `{"code": str}` | `{"text": str, "href": str}`.
  - Maskowanie robi wywołujący (Task 2) na całym tekście przed `parse_howto`.

Zasady parsowania: tekst przed pierwszym `## ` i nagłówki `# ` pomijane; `## Nazwa` zaczyna projekt (nazwa przycięta); kolejne niepuste linie łączone spacją w akapit; `- `, `* `, `1. ` zaczynają element listy (wcięta kolejna linia dokleja się do elementu); fence ``` otwiera kod do zamykającego ``` lub końca pliku (zawartość dosłownie, bez parsowania inline); linia pusta kończy akapit/listę. Inline: `` `x` `` → `{"code"}`, `[t](url)` → `{"text","href"}` gdy `safe_url(url)`, inaczej `{"text": t}`; nierozpoznane znaczniki zostają tekstem. HTML zostaje tekstem.

- [ ] **Step 1: Write the failing tests** (`tests/web/test_howto.py`)

```python
from appcheck.web.howto import parse_howto

DOC = """# Tytuł pomijany
wstęp pomijany

## Parafia-Ryglice
Strona na VPS
w OVH.

### Komunikacja
- front → `api:8080`
- panel [repo](https://github.com/x/y)
  ciąg dalszy
1. pierwszy

```
## nie-projekt
```

## Mawex
tekst
"""

def test_sections_become_projects():
    p = parse_howto(DOC)
    assert [x["name"] for x in p] == ["Parafia-Ryglice", "Mawex"]

def test_blocks():
    b = parse_howto(DOC)[0]["blocks"]
    assert b[0] == {"type": "paragraph", "parts": [{"text": "Strona na VPS w OVH."}]}
    assert b[1] == {"type": "heading", "text": "Komunikacja"}
    assert b[2]["type"] == "list" and b[2]["ordered"] is False
    assert b[2]["items"][0] == [{"text": "front → "}, {"code": "api:8080"}]
    assert b[2]["items"][1] == [{"text": "panel "}, {"text": "repo", "href": "https://github.com/x/y"}, {"text": " ciąg dalszy"}]
    assert b[3] == {"type": "list", "ordered": True, "items": [[{"text": "pierwszy"}]]}
    assert b[4] == {"type": "code", "text": "## nie-projekt"}

def test_unsafe_and_broken_links_become_text():
    b = parse_howto("## A\n[x](javascript:alert(1)) [y](data:text/html,1) [z](\n")[0]["blocks"]
    parts = b[0]["parts"]
    assert all("href" not in p for p in parts)
    assert "".join(p.get("text", "") for p in parts).startswith("x")

def test_html_stays_text():
    b = parse_howto('## A\n<img src=x onerror="a()">\n')[0]["blocks"]
    assert b[0]["parts"] == [{"text": '<img src=x onerror="a()">'}]

def test_crlf():
    p = parse_howto("## A\r\nlinia\r\n")
    assert p == [{"name": "A", "blocks": [{"type": "paragraph", "parts": [{"text": "linia"}]}]}]

def test_unclosed_fence_runs_to_end():
    p = parse_howto("## A\n```\nkod\n## B\n")
    assert len(p) == 1 and p[0]["blocks"] == [{"type": "code", "text": "kod\n## B"}]

def test_empty_and_no_sections():
    assert parse_howto("") == []
    assert parse_howto("tylko wstęp\n") == []
```

- [ ] **Step 2: Run** `pytest tests/web/test_howto.py -v` — Expected: FAIL (`ModuleNotFoundError: appcheck.web.howto`).

- [ ] **Step 3: Implement `parse_howto(text: str) -> list[dict]`** w `appcheck/web/howto.py` (z pomocniczym `_inline(text: str) -> list[dict]`, regex `` `([^`]+)` `` i `\[([^\]]+)\]\(([^)\s]+)\)`; sąsiednie fragmenty tekstowe scalane). `safe_url` importowany z `appcheck.web.projects`.

- [ ] **Step 4: Run** `pytest tests/web/test_howto.py -v` — Expected: PASS.

- [ ] **Step 5: Commit** `git add appcheck/web/howto.py tests/web/test_howto.py && git commit -m "DA-14: parser opisów how-apps-works.md"`

---

### Task 2: Endpoint `/api/howto`, ustawienia, przykład, README

**Files:**
- Modify: `appcheck/web/howto.py` (router), `appcheck/web/settings.py` (property), `appcheck/web/app.py` (include_router), `.gitignore`, `README.md` (nowa sekcja w części Dashboard, po „Uruchomienie”)
- Create: `how-apps-works.example.md`
- Test: `tests/web/test_howto.py`

**Interfaces:**
- Consumes: `parse_howto` (Task 1).
- Produces:
  - `Settings.howto_path -> Path` = `base_dir / "how-apps-works.md"`.
  - `load_howto(path: Path, mask: Callable[[str], str]) -> dict` → `{"projects": list, "missing": bool, "error": str | None}`.
  - `make_router(settings: Settings, mask) -> APIRouter` z `GET /api/howto` zwracającym `load_howto(settings.howto_path, mask)`.
  - Komunikaty błędów: `"Plik how-apps-works.md jest za duży (maks. 256 KiB)"`, `"Plik how-apps-works.md musi być zapisany w UTF-8"`.

- [ ] **Step 1: Write the failing tests** (dopisać do `tests/web/test_howto.py`)

```python
from appcheck.web.howto import MAX_BYTES, load_howto
from .conftest import TOKEN

def test_load_missing(tmp_path):
    assert load_howto(tmp_path / "brak.md", str) == {"projects": [], "missing": True, "error": None}

def test_load_bom_and_mask(tmp_path):
    f = tmp_path / "h.md"
    f.write_bytes("﻿## A\nhasło sekret123\n".encode("utf-8"))
    r = load_howto(f, lambda t: t.replace("sekret123", "***"))
    assert r["projects"][0]["name"] == "A"
    assert "sekret123" not in str(r) and r["error"] is None

def test_load_not_utf8(tmp_path):
    f = tmp_path / "h.md"; f.write_bytes("## Zażółć\n".encode("cp1250"))
    r = load_howto(f, str)
    assert r["projects"] == [] and "UTF-8" in r["error"]

def test_load_too_big(tmp_path):
    f = tmp_path / "h.md"; f.write_bytes(b"a" * (MAX_BYTES + 1))
    assert "za duży" in load_howto(f, str)["error"]

def test_endpoint_requires_login(client):
    assert client.get("/api/howto").status_code == 401

def test_endpoint_reads_file_and_masks_token(authed, settings):
    settings.howto_path.write_text(f"## A\ntoken {TOKEN}\n", encoding="utf-8")
    data = authed.get("/api/howto").json()
    assert data["projects"][0]["name"] == "A" and TOKEN not in str(data)
```

- [ ] **Step 2: Run** `pytest tests/web/test_howto.py -v` — Expected: FAIL (brak `load_howto`).

- [ ] **Step 3: Implement** `Settings.howto_path`, `load_howto` (rozmiar sprawdzany przez `stat()` przed czytaniem, dekodowanie `utf-8-sig`, `mask` na całym tekście przed `parse_howto`), `make_router`; w `create_app` dodać `app.include_router(howto.make_router(settings, mask))`.

- [ ] **Step 4: Run** `pytest tests/web/test_howto.py -v` — Expected: PASS.

- [ ] **Step 5: Plik przykładowy i dokumentacja.** `.gitignore`: dopisać `/how-apps-works.md`. `how-apps-works.example.md`: komentarz o formacie + fikcyjny projekt `## Przykładowa-Aplikacja` z podsekcjami `### Gdzie stoi`, `### Elementy`, `### Komunikacja`, `### Uwagi` (nazwy typu `example.com`, bez prawdziwych adresów). README: sekcja „### Działanie aplikacji (`how-apps-works.md`)” — kopiowanie przykładu, format, że plik jest poza gitem bo repo jest publiczne, zmiany widoczne bez restartu.

- [ ] **Step 6: Run** `git check-ignore how-apps-works.md` — Expected: wypisuje `how-apps-works.md`.

- [ ] **Step 7: Commit** `git add -A appcheck/web tests/web .gitignore README.md how-apps-works.example.md && git commit -m "DA-14: endpoint /api/howto i plik przykładowy"`

---

### Task 3: Zakładka „Działanie” w dashboardzie

**Files:**
- Modify: `appcheck/web/static/index.html` (przycisk zakładki + `<section id="tab-howto">`), `appcheck/web/static/app.js` (render + odświeżanie + przełączanie), `appcheck/web/static/app.css` (styl kart opisu)
- Test: `tests/web/test_frontend.py`

**Interfaces:**
- Consumes: `GET /api/howto` (Task 2).
- Produces (DOM): `button[data-tab=howto]` z tekstem „Działanie” i `<span class="count" id="count-howto">`; `#tab-howto` z `#howto-state` (p.state-line) i `#howto-list` (div.list); karta projektu: `details.card.howto` z `summary` = nazwa projektu.

Render: `renderHowto(data)` — `missing` → w liście `p.empty` „Brak pliku how-apps-works.md — skopiuj how-apps-works.example.md i opisz projekty”; `error` → tekst w `#howto-state`; inaczej karty. Bloki: heading → `h4`, paragraph → `p`, list → `ul`/`ol` z `li`, code → `pre > code`; part `code` → `code`, `href` → `h("a", {href, text})`, `text` → węzeł tekstowy. `refreshAll` pobiera `/api/howto` równolegle z resztą; tablica nazw zakładek w obsłudze kliknięcia dostaje `"howto"`.

- [ ] **Step 1: Write the failing test** — w fixture `server` zapisać `settings.howto_path` (`settings` to `s` po `dataclasses.replace`, ten sam `base_dir`):

```python
settings.howto_path.write_text(
    f"## Projekt {XSS}\n### Komunikacja\n- front → `api`\n- [zły](javascript:alert(1)) [repo](https://github.com/x/y)\n",
    encoding="utf-8")
```

i w `test_dashboard_flow` po zakładce agentów (przed `#btn-start`):

```python
page.click("[data-tab=howto]")
page.wait_for_selector("#howto-list .card")
assert page.inner_text("#count-howto") == "1"
card = page.locator("#howto-list .card").first
assert XSS in card.locator("summary").inner_text()
card.locator("summary").click()
assert card.locator("h4", has_text="Komunikacja").count() == 1
assert card.locator("code", has_text="api").count() == 1
assert card.locator("a[href='https://github.com/x/y']").count() == 1
assert page.locator("#howto-list a[href^='javascript']").count() == 0
assert page.evaluate("window.__xss") is None
```

- [ ] **Step 2: Run** `pytest tests/web/test_frontend.py -v` — Expected: FAIL (timeout na `[data-tab=howto]`).

- [ ] **Step 3: Implement** zmiany w `index.html`, `app.js`, `app.css` zgodnie z Interfaces.

- [ ] **Step 4: Run** `pytest tests/web/test_frontend.py -v` — Expected: PASS (w tym `test_frontend_never_uses_innerhtml`).

- [ ] **Step 5: Pełne testy** — `pgrep -af "jest|playwright|nx e2e|vitest"` (pusto lub poczekać), potem `pytest -q`. Expected: wszystkie PASS.

- [ ] **Step 6: Commit** `git add appcheck/web/static tests/web/test_frontend.py && git commit -m "DA-14: zakładka Działanie w dashboardzie"`
