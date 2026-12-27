---
name: "ShipGuard AI"
description: "Engineering command center design system for ShipGuard AI — Self-Learning Deployment Intelligence."
---

## Overview

ShipGuard AI is a self-learning deployment intelligence platform and engineering command center. The visual language is built for DevOps engineers, SREs, and release managers who need instant clarity under pressure: deep navy surfaces, crisp 1px borders, tabular monospace telemetry, and restrained semantic color coding.

The aesthetic rejects generic AI SaaS tropes—no purple-to-pink gradients, no glowing orbs, no glassmorphism, and no decorative robot illustrations. Every visual signal serves operational truth: risk severity, CI/CD outcome, memory verification, and measured benchmark performance.

## Colors

The palette anchors on a deep navy canvas (`#0B1421`) with two stepped dark surfaces (`#14283D` for primary panels and `#192F45` for secondary/nested containers) separated by crisp `#2C4561` borders. Azure emphasizes primary actions and active navigation; mint is reserved for successful and verified outcomes. The shared shield, release arrow, and check mark appears throughout the interface.

- **Background (`#0B1421`) & Surface (`#14283D`):** Deep navy tones prevent halation and keep long-duration engineering sessions comfortable.
- **Primary (`#1769B4`):** Deep azure is reserved for primary CTAs with light text; brighter azure is used for focus and active pipeline nodes.
- **Semantic Status:** Emerald (`#42D7B5`) for verified/passed, Amber (`#F5A524`) for medium risk/warning/degraded, and Coral Red (`#F87171`) for critical risk/failed runs.

```yaml
colors:
  background: "#0B1421"
  on-background: "#EFF6FD"
  surface: "#14283D"
  on-surface: "#EFF6FD"
  surface-secondary: "#192F45"
  on-surface-secondary: "#A6BDD1"
  surface-hover: "#203A54"
  border: "#2C4561"
  primary: "#1769B4"
  accent: "#2583D8"
  focus: "#75B9FF"
  on-primary: "#FFFFFF"
  primary-container: "#173C61"
  on-primary-container: "#B9DFFF"
  success: "#42D7B5"
  on-success: "#002114"
  success-container: "#14382F"
  on-success-container: "#A6F3DE"
  warning: "#F5A524"
  on-warning: "#2D1600"
  warning-container: "#3A2204"
  on-warning-container: "#FDE68A"
  critical: "#F87171"
  on-critical: "#410002"
  critical-container: "#3D1214"
  on-critical-container: "#FECACA"
  muted: "#64748B"
  text-primary: "#EFF6FD"
  text-secondary: "#A6BDD1"
```

## Typography

**Space Grotesk Variable** handles the brand and headings; **Inter** with system fallbacks handles body text and navigation. **JetBrains Mono** renders commit hashes, branch names, code diffs, latency numbers, confusion matrix counts, and technical identifiers with `tabular-nums` alignment.

```yaml
typography:
  display-lg:
    fontFamily: "Space Grotesk Variable"
    fontSize: 36px
    fontWeight: 700
    lineHeight: 44px
    letterSpacing: -0.75px
  display-lg-mobile:
    fontFamily: "Space Grotesk Variable"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 34px
    letterSpacing: -0.5px
  headline-lg:
    fontFamily: "Space Grotesk Variable"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 32px
    letterSpacing: -0.35px
  headline-md:
    fontFamily: "Space Grotesk Variable"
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

Hierarchy is established through stepped navy tonal surfaces (`#0B1421` → `#14283D` → `#192F45`) and crisp `1px` `#2C4561` structural borders rather than heavy drop shadows or frosted blurs. Interactive cards use subtle border brightening on hover and clean focus rings (`#75B9FF`) for keyboard accessibility.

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
