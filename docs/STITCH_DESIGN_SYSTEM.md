---
name: "ReleaseMind AI"
description: "Engineering command center design system for ReleaseMind AI — Self-Learning Deployment Intelligence."
---

## Overview

ReleaseMind AI is a self-learning deployment intelligence platform and engineering command center. The visual language is built for DevOps engineers, SREs, and release managers who need instant clarity under pressure: deep obsidian surfaces, crisp 1px borders, tabular monospace telemetry, and restrained semantic color coding.

The aesthetic rejects generic AI SaaS tropes—no purple-to-pink gradients, no glowing orbs, no glassmorphism, and no decorative robot illustrations. Every visual signal serves operational truth: risk severity, CI/CD outcome, memory verification, and measured benchmark performance.

## Colors

The palette anchors on a deep obsidian canvas (`#0B0E12`) with two stepped dark surfaces (`#141A21` for primary panels and `#1B242D` for secondary/nested containers) separated by crisp `#26313B` borders. A restrained teal accent (`#2DD4BF`) highlights primary actions, active navigation, and verified Hindsight memory connections.

- **Background (`#0B0E12`) & Surface (`#141A21`):** Deep neutral obsidian tones prevent halation and keep long-duration engineering sessions comfortable.
- **Primary (`#2DD4BF`):** Reserved for primary CTAs, active pipeline nodes, and focus states. Paired with `#00201C` (`on-primary`) for WCAG AA/AAA contrast.
- **Semantic Status:** Emerald (`#34D399`) for verified/passed, Amber (`#F5A524`) for medium risk/warning/degraded, and Coral Red (`#F87171`) for critical risk/failed runs.

```yaml
colors:
  background: "#0B0E12"
  on-background: "#F1F5F9"
  surface: "#141A21"
  on-surface: "#F1F5F9"
  surface-secondary: "#1B242D"
  on-surface-secondary: "#94A3B8"
  surface-hover: "#222D38"
  border: "#26313B"
  primary: "#2DD4BF"
  on-primary: "#00201C"
  primary-container: "#003731"
  on-primary-container: "#B5FFF1"
  success: "#34D399"
  on-success: "#002114"
  success-container: "#083324"
  on-success-container: "#A7F3D0"
  warning: "#F5A524"
  on-warning: "#2D1600"
  warning-container: "#3A2204"
  on-warning-container: "#FDE68A"
  critical: "#F87171"
  on-critical: "#410002"
  critical-container: "#3D1214"
  on-critical-container: "#FECACA"
  muted: "#64748B"
  text-primary: "#F1F5F9"
  text-secondary: "#94A3B8"
```

## Typography

**Inter** handles all interface prose, navigation, and headings with tight tracking on display metrics. **JetBrains Mono** renders commit hashes, branch names, code diffs, latency numbers, confusion matrix counts, and technical identifiers with `tabular-nums` alignment.

```yaml
typography:
  display-lg:
    fontFamily: "Inter"
    fontSize: 36px
    fontWeight: 700
    lineHeight: 44px
    letterSpacing: -0.75px
  display-lg-mobile:
    fontFamily: "Inter"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 34px
    letterSpacing: -0.5px
  headline-lg:
    fontFamily: "Inter"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 32px
    letterSpacing: -0.35px
  headline-md:
    fontFamily: "Inter"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 26px
    letterSpacing: -0.2px
  title-sm:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0px
  body-md:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0.1px
  label-sm:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.2px
  mono-lg:
    fontFamily: "JetBrains Mono"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 30px
    letterSpacing: -0.5px
  mono-md:
    fontFamily: "JetBrains Mono"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0px
  mono-sm:
    fontFamily: "JetBrains Mono"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 16px
    letterSpacing: 0px
```

## Layout & Spacing

The application uses a persistent collapsible left sidebar (`240px` expanded, `68px` collapsed on desktop; slide-over drawer on mobile/tablet) paired with a sticky `56px` global header and a fluid `12-column` main workspace grid. A strict `4px`/`8px` spacing scale keeps metric cards, diff viewers, and tables aligned.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 48px
  page-margin: 24px
```

## Elevation & Depth

Hierarchy is established through stepped obsidian tonal surfaces (`#0B0E12` → `#141A21` → `#1B242D`) and crisp `1px` `#26313B` structural borders rather than heavy drop shadows or frosted blurs. Interactive cards use subtle border brightening on hover and clean focus rings (`#2DD4BF`) for keyboard accessibility.

## Shapes

Sharp, technical geometry with restrained corner radii keeps the interface crisp and engineered.

```yaml
rounded:
  sm: 4px
  DEFAULT: 6px
  md: 8px
  lg: 12px
  full: 9999px
```

## Motion & Micro-interaction

Interactions are crisp and purposeful (150–250ms) for sidebar collapse, tab switching, accordion expansion, and button feedback. Longer animations (450ms+) are reserved exclusively for active AI pipeline progression and Hindsight memory retrieval visualizations. All motion respects `prefers-reduced-motion: reduce`.

```yaml
motion:
  state-change:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-enter:
    duration: 240ms
    delay: 0ms
    timingFunction: cubic-bezier(0.16, 1, 0.3, 1)
  surface-exit:
    duration: 180ms
    delay: 0ms
    timingFunction: cubic-bezier(0.4, 0, 1, 1)
  pipeline-step:
    duration: 450ms
    delay: 0ms
    timingFunction: cubic-bezier(0.22, 1, 0.36, 1)
```

## Voice & Content Strategy

Copy is concise, technical, and transparent. Actions use verb-first labels (`Run Risk Analysis`, `Connect Repository`, `Retain in Memory`). All preview telemetry, benchmark numbers, and integration statuses are explicitly marked as **Illustrative Preview Data** or **Controlled Demo** so operators never confuse design-preview fixtures with live FastAPI production results.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
- **Tabs** → `@components/tabs.html` — `tabs-horizontal`, `tabs-with-icon`
