# Accessibility Verification Report (WCAG 2.2 AA) — MOOL (मूल)

## Automated `axe-core` Results (Playwright)
Executed via `apps/web/tests/e2e/officer-flow.spec.ts` against production Next.js build (`next start`):
- **Screens tested**: `/login`, `/` (Issues), `/issues/CLU-PUB-HP1042`, `/interventions`, `/help`
- **Configurations**: English (`lang="en"`) + Hindi (`lang="hi"`), Light mode + Dark mode
- **Result**: **0 serious violations, 0 critical violations** (all 5 screens passed).
- **Issues caught & fixed during verification**:
  - WCAG 2.5.3 `label-content-name-mismatch` on theme toggle button (fixed by aligning visible text and accessible name).
  - WCAG 1.4.3 `color-contrast` on dark-mode links (fixed by adding Tailwind v4 PostCSS config and `a { color: inherit; }`).

## Manual Screen-Reader & Keyboard Checklist
- [x] **Skip link**: `"Skip to main content"` (`#main-content`) is first focusable element on every page.
- [x] **Landmarks**: `<header>`, `<nav aria-label="Primary">`, `<main id="main-content">` present on all pages.
- [x] **Language attribute**: `<html lang="en">` switches dynamically to `<html lang="hi">` when toggling Hindi.
- [x] **Touch targets**: Interactive buttons, links, inputs, and selects enforce `min-h-[44px]`.
- [x] **Non-color-only trend**: Trend column renders arrow + text (`↑ Rising` / `↓ Falling` / `→ Steady`).
- [x] **Chart alternative**: Recharts before/after chart on `/interventions` includes a full semantic `<table>` fallback (`Weekly complaint counts`).
- [x] **Reduced motion**: `@media (prefers-reduced-motion: reduce)` disables transitions/animations in `globals.css`.
- [ ] **Manual NVDA / VoiceOver pass**: Recommended during Week 2 pilot UAT with nodal officers.
