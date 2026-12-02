"""Opisy działania aplikacji (how-apps-works.md): parser markdownu na bloki i endpoint /api/howto."""
from appcheck.web.howto import MAX_BYTES, load_howto, parse_howto

from .conftest import TOKEN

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
    assert b[2]["items"][1] == [{"text": "panel "}, {"text": "repo", "href": "https://github.com/x/y"},
                                {"text": " ciąg dalszy"}]
    assert b[3] == {"type": "list", "ordered": True, "items": [[{"text": "pierwszy"}]]}
    assert b[4] == {"type": "code", "text": "## nie-projekt"}
    assert len(b) == 5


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
    assert p == [{"name": "A", "summary": [], "blocks": [{"type": "paragraph", "parts": [{"text": "linia"}]}]}]


def test_unclosed_fence_runs_to_end():
    p = parse_howto("## A\n```\nkod\n## B\n")
    assert len(p) == 1 and p[0]["blocks"] == [{"type": "code", "text": "kod\n## B"}]


def test_empty_and_no_sections():
    assert parse_howto("") == []
    assert parse_howto("tylko wstęp\n") == []


def test_load_missing(tmp_path):
    assert load_howto(tmp_path / "brak.md", str) == {"projects": [], "missing": True, "error": None}


def test_load_bom_and_mask(tmp_path):
    f = tmp_path / "h.md"
    f.write_bytes("\ufeff## A\nhasło sekret123\n".encode("utf-8"))
    r = load_howto(f, lambda t: t.replace("sekret123", "***"))
    assert r["projects"][0]["name"] == "A"
    assert "sekret123" not in str(r) and r["error"] is None


def test_load_not_utf8(tmp_path):
    f = tmp_path / "h.md"
    f.write_bytes("## Zażółć\n".encode("cp1250"))
    r = load_howto(f, str)
    assert r["projects"] == [] and "UTF-8" in r["error"]


def test_load_too_big(tmp_path):
    f = tmp_path / "h.md"
    f.write_bytes(b"a" * (MAX_BYTES + 1))
    r = load_howto(f, str)
    assert r["projects"] == [] and "za duży" in r["error"]


def test_endpoint_requires_login(client):
    assert client.get("/api/howto").status_code == 401


def test_endpoint_reads_file_and_masks_token(authed, settings):
    settings.howto_path.write_text(f"## A\ntoken {TOKEN}\n", encoding="utf-8")
    data = authed.get("/api/howto").json()
    assert data["projects"][0]["name"] == "A" and TOKEN not in str(data)


def test_hash_without_space_is_text():
    p = parse_howto("## A\n#1 priorytet\n##B\n")
    assert [x["name"] for x in p] == ["A"]
    assert p[0]["blocks"] == [{"type": "paragraph", "parts": [{"text": "#1 priorytet ##B"}]}]


def test_real_file_and_its_copies_are_gitignored():
    import subprocess
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    names = ["how-apps-works.md", "how-apps-works.md.txt", "how-apps-works.md~", "how-apps-works.md.bak",
             ".how-apps-works.md.swp", "docs/how-apps-works.md"]
    for name in names:
        r = subprocess.run(["git", "check-ignore", "-q", name], cwd=root)
        assert r.returncode == 0, f"{name} nie jest ignorowany"
    assert subprocess.run(["git", "check-ignore", "-q", "how-apps-works.example.md"], cwd=root).returncode == 1


def test_quote_lines_become_card_summary():
    p = parse_howto("## A\n> Front: Angular na OVH Hosting\n> Back: `Nest` na OVH VPS\nopis\n")[0]
    assert p["summary"] == [[{"text": "Front: Angular na OVH Hosting"}], [{"text": "Back: "}, {"code": "Nest"}, {"text": " na OVH VPS"}]]
    assert p["blocks"] == [{"type": "paragraph", "parts": [{"text": "opis"}]}]


def test_summary_empty_without_quotes():
    assert parse_howto("## A\nopis\n")[0]["summary"] == []
