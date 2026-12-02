# DA-14: Zakładka „Działanie aplikacji” — projekt

## Cel i powód

Opis tego, jak działają kolejne aplikacje użytkownika: gdzie są postawione, z jakich elementów
się składają i jak się komunikują. Opisy podaje użytkownik, Claude spisuje je w dokumencie,
a dashboard (PWA, używany z telefonu) pokazuje je w osobnej zakładce — jeden opis na projekt
(np. „Parafia-Ryglice” obejmuje stronę i panel admina).

## Cele / poza zakresem

- Cel: jeden plik markdown, sekcja na projekt, czytelny podgląd w telefonie.
- Poza zakresem: tabele i obrazki w markdownie, powiązanie kart z wynikami sprawdzeń (Serwery),
  pobieranie opisów z repozytoriów aplikacji.
- Anty-cel: szczegóły infrastruktury w publicznym repo; wstawianie HTML-a do strony.

## Ograniczenia

- Repo `app-working-check` jest publiczne → treść opisów nie trafia do gita.
- Frontend wstawia dane wyłącznie przez `textContent` / `createElement` (`app.js`).
- Bez nowych zależności (wersje przypięte w `requirements.txt`).

## Rozważone podejścia

1. **Jeden plik w tym repo, sekcje per projekt** — wybrane. Wiedza o wdrożeniu i komunikacji
   jest przekrojowa (wiele repo na aplikację, pozycje bez repo), jedno miejsce edycji,
   brak dodatkowych zapytań do GitHub API i uprawnień tokenu.
2. Opis w repo każdej aplikacji, pobierany przez dashboard — odrzucone: limit API, uprawnienie
   do treści repo, prywatne repo, brakujące pliki, rozproszona edycja.

Renderowanie markdownu:

1. **Serwer parsuje prosty podzbiór markdownu na bloki JSON, frontend składa je przez `h()`** — wybrane.
2. Biblioteka markdown + sanitizer i `innerHTML` — odrzucone (nowe zależności, łamie zasadę `textContent`).
3. Surowy tekst w `<pre>` — odrzucone (nieczytelne na telefonie, linki nieklikalne).

## Decyzje

- **Plik:** `how-apps-works.md` obok `apps.yaml` (ten sam katalog co `settings.config_path`),
  w `.gitignore`. W repo `how-apps-works.example.md` z przykładowym, fikcyjnym projektem.
- **Format:** `## Nazwa projektu` = karta. Wewnątrz: `###` podsekcje (sugerowane: Gdzie stoi,
  Elementy, Komunikacja, Uwagi), akapity, listy `-`/`*`, bloki ``` ``` ```, inline `` `kod` ``
  i `[tekst](url)`. Tekst przed pierwszym `##` jest pomijany.
- **Backend:** moduł `appcheck/web/howto.py`, `GET /api/howto` za logowaniem jak pozostałe
  endpointy. Plik czytany przy każdym żądaniu (zmiany widoczne bez restartu). Odpowiedź:
  `{"projects": [{"name", "blocks": [...]}], "missing": bool}`. Bloki:
  `{"type": "heading"|"paragraph"|"list"|"code", ...}`, tekst akapitów/list jako lista
  fragmentów `{"text"}` / `{"code"}` / `{"text", "href"}`. Cały tekst przez `mask()`; `href`
  przez `safe_url` (niebezpieczne linki → zwykły tekst). Limit rozmiaru pliku (np. 256 KiB).
- **Frontend:** zakładka „Działanie” z licznikiem projektów, karta na projekt jako `<details>`,
  budowana wyłącznie przez `h()`. Brak pliku → podpowiedź, jak go założyć.
- **Testy:** parser (nagłówki, listy, kod, linki, `javascript:`/`data:` linki, HTML w treści
  zostaje tekstem, maskowanie sekretów) i endpoint (brak pliku, wymagane logowanie).
- **Praca:** gałąź i PR `DA-14`.

## Dla wykonawcy

Szczegóły stylu kart (CSS), dokładny kształt JSON bloków i nazwy funkcji parsera.
