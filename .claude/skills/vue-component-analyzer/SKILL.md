---
name: vue-component-analyzer
description: Analyze the structure of the Vue 3 components in client/src and suggest optimizations for rendering performance and code reuse. Use when asked to "analyze Vue components", "review component structure", "find duplicate Vue code", "make the frontend faster", "suggest Vue optimizations", or before a refactor of client/src. Read-only: it reports suggestions and does not edit files.
---

# Vue component analyzer

This skill gives a ranked list of optimizations for the Vue 3 single-file components (SFCs) in `client/src`. It does not change code. To apply a suggestion, give it to the `vue-expert` subagent, as CLAUDE.md requires for `.vue` changes.

## Step 1: Run the scanner

```bash
python3 .claude/skills/vue-component-analyzer/scripts/scan.py client/src
```

The scanner is read-only and uses the Python standard library. It prints:

- A size table for each component: total lines, template, script, and style lines, and the counts of `ref`, `computed`, and `watch`. A component with more than 400 lines is marked `LARGE`.
- Signals with line numbers. Each signal is a regex lead, not a finding.
- Functions that two or more components define with the same name.
- Component functions with the same name as a function in a shared `.js` file.

Add `--json` for output that a script can read. Run `--self-test` after you change the scanner.

## Step 2: Confirm each lead

Read the code at each reported line before you report it. Drop the false positives. Use this table to decide.

| Signal | Confirm that | Suggestion |
|---|---|---|
| `vfor_index_key` | The list can reorder, filter, or change length | Key by a stable id: `sku`, `id`, `month`, `order_number` |
| `vfor_no_key` | The element is a `v-for` without `:key` | Add a stable `:key` |
| `vif_with_vfor` | `v-if` and `v-for` are on the same element | Filter in a `computed`, or move `v-if` to a wrapper `<template>` |
| `call_in_template` | The call is not cheap and runs for each row on each render | Move it into a `computed` that maps the list one time |
| `deep_watch` | The watched value is a large array or object | Watch the specific field, or replace the watch with a `computed` |
| `direct_axios`, `hardcoded_api_url` | The call bypasses `client/src/api.js` | Add a method to `api.js` and call that method |
| `inline_style` | The style is static, not bound to data | Move it to a class in the component style block |
| `console_log` | The log is not intentional debug output | Remove it |
| Duplicate functions | The bodies do the same work, not only share a name | Move the function to `client/src/utils/` or a composable |
| `LARGE` component | Parts of the template have their own state or repeat | Extract a child component, for example a KPI card or a chart panel |

Also look for these patterns, which the scanner does not detect:

- The same `onMounted` load code (loading flag, try, catch, error ref) in many views. Suggest a `useApiData(fetcher)` composable.
- A filter `watch` that is the same in many views. Suggest that `useFilters` exposes the watch, or a composable that reloads on a filter change.
- Large lists with no pagination or virtualization.
- `computed` properties that sort or filter a full list again for each small change.
- Copied CSS blocks (cards, tables, badges) in many components. Suggest shared classes in `App.vue`, which CLAUDE.md names as the global style file.

## Step 3: Report

Write the report in this order:

1. **Summary:** the number of components, the largest components, and the three changes with the most value.
2. **Performance:** each finding with `file:line`, the problem, the change, and the effect.
3. **Code reuse:** each duplicate with every location, and where the shared code goes (a file in `client/src/utils/` or a composable in `client/src/composables/`).
4. **Not changed:** the leads that you dropped, and why. This shows the reader the scanner noise.

Rank each finding as **High** (visible slowness, wrong list updates, or a bug), **Medium** (repeated code in three or more places), or **Low** (style or cleanup). Give an effort of S, M, or L. Do not report a finding that you did not confirm in the code.

## Rules

- Do not edit files. This skill only reports.
- Follow the project rules in `CLAUDE.md` and `client/CLAUDE.md`: Composition API, stable `v-for` keys, raw data in `ref`, derived data in `computed`.
- A suggested change that alters logic needs a comment that says why. This is a rule in CLAUDE.md.
