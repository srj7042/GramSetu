# Design System — GramSetu

**World:** Village Milestone & Wayfinder (`seed:b4ba1e3b6822ef80`)
**Mode:** Operate (mobile-first Android PWA for outdoor daylight)

## Color Palette
| Token | Value | Role |
| :--- | :--- | :--- |
| `--gs-stone` | `#F9F7F1` | Lime-washed stone background (daylight-legible) |
| `--gs-surface` | `#FFFFFF` | High-contrast content bands |
| `--gs-surface-muted` | `#EFECE3` | Subtle divider & inactive tab fill |
| `--gs-forest` | `#14452B` | Deep agricultural green (top shell, bottom nav, primary CTAs) |
| `--gs-forest-hover` | `#0F3521` | Primary CTA hover / header border |
| `--gs-forest-soft` | `#E3F1E8` | Verified match badge tint |
| `--gs-marigold` | `#D97706` | Directional "Next Step" signpost band, active bottom-nav highlight, focus rings |
| `--gs-marigold-soft` | `#FEF3C7` | Uncertainty warnings, offline banner, needs-info badges |
| `--gs-ink` | `#18211B` | Primary text |
| `--gs-ink-muted` | `#46544B` | Secondary text (≥4.5:1 contrast on `#F9F7F1` and `#FFFFFF`) |
| `--gs-border` | `#D4CEC0` | Crisp 1.5px/2px structural borders |

## Typography
- **Latin:** `Plus Jakarta Sans` (`--font-jakarta`)
- **Devanagari:** `Noto Sans Devanagari` (`--font-devanagari`)
- **Numerals:** `tabular-nums` (`font-variant-numeric: tabular-nums`) on land acres, rupee amounts, and confidence scores.
- **Line Measure:** `max-w-[68ch]` on prose, advisories, and assistant messages.

## Signature Move
- **Marigold Directional Signpost Band:** Every primary farmer screen opens with a high-contrast `#D97706` signpost band pointing directly to the farmer's next concrete action, paired with `#14452B` action bands carrying right-aligned tabular metrics.

## Accessibility & Browser Surfaces
- Minimum 44–48px touch targets on primary buttons and language selectors.
- Explicit icon + text status badges (never color-only).
- Custom `::selection`, `:focus-visible` (`2.5px solid #D97706`), custom scrollbar, and `prefers-reduced-motion` support.
