# UI map

Run once per repo with a user interface, so new screens are built from what the product already has. The result is `.sensei/ui.md` plus a golden screen in `.sensei/ref/`. Craft reads them; nothing is rediscovered per screen.

Skip this for repos without UI. Keep the whole map under ~80 lines: it is loaded on every UI task.

## 1. Find the building blocks

Search, do not read everything. Look for:

- **Layout**: page shell, header, sidebar, section, card, grid. Where a new screen is mounted (router file, nav list).
- **Data**: table or data grid, list, pagination, filters, search, empty state, skeleton or spinner, error banner, toast.
- **Forms**: input, select, date picker, validation messages, submit button, dialog or drawer.
- **Tokens**: colors, spacing, radius, typography. CSS variables, a theme file, Tailwind config, or a `styles/` folder.
- **Words**: i18n files and their key style, date, number and currency formatting helpers, the tone of existing labels and errors.
- **Permissions**: how a screen hides or disables what the user may not do.
- **Data access**: the API client, how screens fetch and cache, how errors surface.

For each, note the import path and one line on how it is used. If two components do the same job, name the one used most (count imports) and mark the other "avoid".

## 2. Golden screen

Ask the user, with your guess: "Which screen is the best in the product today?" When the app runs and you have a browser tool, save a screenshot of it into `.sensei/ref/` (default state, and empty if it has one). If the app cannot run now, name the screen and its file; screenshots can come later.

## 3. Dev server

Write how to run and reach a screen:

- the dev command and address (`commands.dev` and `run` in config; name them here, do not repeat a different address), how to sign in (a seeded user, or the user in the browser pane).

## 4. Write `.sensei/ui.md`

```markdown
# UI map

## Run
- Dev: `npm run dev` in `web/` → http://localhost:5173 · sign in: the seeded `demo` user

## Building blocks
| Need | Use | Avoid |
|---|---|---|
| Page shell | `components/Page.tsx` (`<Page title actions>`) | |
| Table | `components/DataTable.tsx`: sorting, paging, empty slot | `components/Table.tsx` (old) |
| Empty state | `components/Empty.tsx` (icon, title, action) | |
| Error | `components/ErrorBanner.tsx` + `toast.error` | `alert()` |
| Form | `components/Field.tsx` + `useForm` | |

## Tokens
- Colors: `var(--color-*)` in `styles.css`; never raw hex in components.
- Spacing: `var(--space-1..8)`.

## Words
- i18n: `t("invoices.empty.title")` in `i18n/tr.json`, `i18n/en.json`.
- Money: `formatMoney(value, currency)`; dates: `formatDate`.
- Tone: short, verb first ("Save price list"), no "Error occurred".

## Golden screen
- Contracts list: `screens/Contracts.tsx` · `.sensei/ref/contracts-default.png`
```

