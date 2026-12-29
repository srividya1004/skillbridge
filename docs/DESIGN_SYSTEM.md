# SkillBridge — Locked Design System (Stage 1 Baseline)

All future pages, components, and stages must follow this approved design system without exception.

## 1. Brand Identity & Logo Rules
- **Original Asset**: `frontend/public/brand/SkillBridge Gradient Arch Logo.png` (`1774x887` RGBA transparent PNG, `2:1` aspect ratio). Never redraw or alter.
- **Header Usage (`BrandLogo.jsx`)**: Render directly in the navigation header with zero white box, border, or shadow. In dark mode (`[data-theme="dark"]`) or on dark panels (`onDark`), apply the soft white halo `drop-shadow` filter so the dark navy wordmark remains crisp and legible.
- **Footer Usage**: **Do not place the logo in the footer.** Use the standard 4-column application footer (Brand summary, Platform, Support, Legal links + copyright).

## 2. Color Tokens (`frontend/src/styles/tokens.css`)
| Token | Value | Usage |
|---|---|---|
| `--sb-navy` | `#063B65` | Brand primary dark, dark-hover primary buttons |
| `--sb-blue` | `#087DB4` | Brand accent, focus rings, active borders |
| `--sb-blue-accessible` | `#06628E` | Accessible light-mode primary buttons & links |
| `--sb-cyan` | `#00A9C5` | Secondary gradient accent & dark-mode highlights |
| `--sb-green` | `#10B981` | Verified/success states & accents |
| `--sb-green-accessible` | `#059669` | Accessible light-mode success text/buttons |
| `--sb-lime` | `#B6D934` | Subtle accent highlights |
| `--sb-bg` | `#F5F8FC` (light) / `#0B1424` (dark) | Page background |
| `--sb-surface` | `#FFFFFF` (light) / `#17263B` (dark) | Cards, modals, sidebars |
| `--sb-border` | `#D8E2EF` (light) / `#2A4060` (dark) | Subtle borders |
| `--sb-text` | `#0B1424` (light) / `#F1F5F9` (dark) | Primary text |
| `--sb-text-muted` | `#475569` (light) / `#94A3B8` (dark) | Secondary text |

## 3. Typography & Layout Container
- **Fonts**: `Plus Jakarta Sans` for headings (`h1`–`h6`), `Inter` for body, with `system-ui, -apple-system, sans-serif` fallbacks.
- **Responsive Container (`.sb-container`)**: `max-width: 1380px` centered with adaptive horizontal padding (`1rem` mobile, `1.5rem` `640px+`, `2.5rem` `1024px+`, `3rem` `1440px+`).
- **Mobile-First Scaling**: Keep mobile headings compact (`text-3xl sm:text-4xl lg:text-5xl`) and verify zero horizontal overflow across `320px`, `390px`, `457px`, `768px`, `1024px`, `1366px`, `1440px`, and `1920px`.

## 4. Surfaces, Illustrations & Motion
- **Minimal Glassmorphism (`.sb-glass`)**: `backdrop-filter: blur(12px)` with subtle border on sticky headers and featured callout cards.
- **3D Illustrations**: Use WebP-optimized (`15–35 KB`) 3D isometric illustrations in `frontend/public/illustrations/` with `loading="lazy"` below the fold. No human photos, stock portraits, or skeleton-bar placeholder graphics. Frame illustrations in `IllustrationFrame` (`rounded-2xl sm:rounded-3xl`, soft border, subtle theme-adaptive glow) so they integrate naturally in both light and dark themes.
- **Motion & Accessibility**: Keep transitions `150–250ms` (`--sb-duration: 200ms`), support `prefers-reduced-motion: reduce`, maintain visible `focus-visible` outlines, and label all interactive controls (`aria-label`).
- **Honest UI**: Never display fabricated scores, statistics, or dummy integrations. Mark upcoming features `Coming soon` and unconfigured integrations `Not configured`.
