"""Opisy działania aplikacji (how-apps-works.md): parser markdownu na bloki i endpoint /api/howto."""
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
    assert p == [{"name": "A", "blocks": [{"type": "paragraph", "parts": [{"text": "linia"}]}]}]


def test_unclosed_fence_runs_to_end():
    p = parse_howto("## A\n```\nkod\n## B\n")
    assert len(p) == 1 and p[0]["blocks"] == [{"type": "code", "text": "kod\n## B"}]


def test_empty_and_no_sections():
    assert parse_howto("") == []
    assert parse_howto("tylko wstęp\n") == []
