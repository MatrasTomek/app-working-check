# Działanie aplikacji

Skopiuj ten plik do `how-apps-works.md` (jest w .gitignore — repo jest publiczne) i opisz swoje projekty.
Każda sekcja `## Nazwa projektu` to jedna karta w zakładce „Działanie” dashboardu.
Obsługiwane: `###` podsekcje, akapity, listy `-` / `1.`, bloki kodu ```, `kod` i [linki](https://example.com).
Linie `>` pod nazwą projektu to krótkie podsumowanie widoczne na zwiniętej karcie.
Tekst przed pierwszym `##` (jak ten) jest pomijany.

## Przykładowa-Aplikacja

> Front: Angular na hostingu statycznym
> Back: Nest na VPS (Docker)
> Baza: PostgreSQL

Strona firmowa z panelem administracyjnym do edycji treści.

### Gdzie stoi
- frontend: hosting statyczny, domena `www.example.com`
- backend (API + panel): VPS, `api.example.com`, kontener Docker
- baza danych: na tym samym VPS, dostępna tylko lokalnie

### Elementy
- [repozytorium frontendu](https://github.com/example/front)
- [repozytorium backendu](https://github.com/example/api)

### Komunikacja
1. Przeglądarka pobiera stronę z hostingu statycznego.
2. Strona woła API pod `https://api.example.com/v1` (CORS tylko dla `www.example.com`).
3. API łączy się z bazą przez `localhost`.

### Uwagi
Wdrożenie: push na `main` → GitHub Actions buduje i wysyła na serwer.
