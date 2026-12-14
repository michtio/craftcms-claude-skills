# Building from a Static HTML Reference

A site built from an approved static HTML prototype starts from an extraction of that prototype: one JSON file per prototype commit, holding its screens (with their variants, languages and themes), the states of each screen, its components and their variants (from the `data-component` and `data-variant` markers, with the addresses that use each), its texts per language under stable keys, its tokens, its data shapes and its prototype-only notes. This reference maps each part onto a Craft site. The prototype is the source of truth for what the site looks like and says; the spec is the source of truth for what it does.

## Table of Contents

- [The Mapping](#the-mapping)
- [Order of Work](#order-of-work)
- [Matching the Prototype Box for Box](#matching-the-prototype-box-for-box)
- [What Stays Out](#what-stays-out)

## The Mapping

| Extraction part | Where it goes in the site |
|---|---|
| Screens | Each screen becomes a template with its route: an entry screen gets a section whose URI format and template path point at the router and a view per entry type (`boilerplate-routing.md`, How Craft Connects to the Template Chain); a screen with no entry behind it (search, account, a listing on its own URL) gets a rule in `config/routes.php` pointing at its template. |
| States | Each state of a screen (empty, loading, error, opened, validation) becomes a branch the screen's view template renders from its data, never a separate page: an empty listing renders its empty text, a form re-renders with its errors, an opened disclosure is the component's open state. |
| Components and variants | Each component becomes one atomic Twig component in `_atoms/`, `_molecules/` or `_organisms/` with a props file declaring its data interface, and each variant becomes a variant file that extends the base, never a conditional or a second copy (`atomic-patterns.md`, `component-inventory.md` for the tier and the name). |
| Data shapes | Each data shape becomes sections, entry types and fields: a record becomes an entry type in a section (or a nested entry type in a Matrix field when it only lives inside another record), each field name becomes a field with the type its inferred type and samples call for (`craft-content-modeling` for the section type, field type and layout). |
| Sample data | The prototype's sample data becomes synthetic seed content: a console command, or a content migration that returns early outside local and demo environments (`App::env('CRAFT_ENVIRONMENT')`), since migrations run on every environment, that creates entries through Craft's services, with values that look like the samples but describe no real person or company (`craftcms` → `migrations.md`, Content Migrations). |
| Texts | Every interface text, label and screen-reader text becomes a static translation: one key per text in `translations/<language>/site.php`, rendered with `|t`, with the prototype's wording kept exactly. Craft's key is the source-language message itself; if the extraction's stable keys (`nav.home`) are used instead, every language, the source language included, needs its own file (`multi-site-patterns.md`, Static Translations). A text editors own (a heading, an intro, a call to action) becomes a field on the entry type instead, translated per site. |
| Tokens | Tokens per theme become the Tailwind theme: the computed `:root` custom properties become the primitive and semantic layers, set per theme under its selector, and the prototype's `@theme` block maps them to utilities (this assumes Tailwind v4's CSS-first `@theme`; on Tailwind v3 the same mapping lives in `theme.extend` in `tailwind.config.js`, with the custom properties referenced as `var(--...)`; see the `tailwind-v3` skill), so components use `bg-brand-surface`, never a hardcoded value (`tailwind-conventions.md`, CSS & Theming Conventions). |
| Prototype-only content | Prototype-only notes, callouts, proposed badges and walk-through tooling are read as notes for the spec and are never built. |

## Order of Work

1. Tokens and the Tailwind theme first, so every component reads the same values.
2. Shared components next, the ones used on the most screens first, each with all of its variants.
3. Data shapes: sections, entry types and fields, then the synthetic seed content.
4. Screens, one slice each, in the order the plan names them, each with its states and texts.

## Matching the Prototype Box for Box

A fidelity check compares each built screen with its prototype address, per width and theme, and matches marked component boxes. A built component carries the same `data-component` and `data-variant` markers the prototype uses, on its root element, while `devMode` is on. Production never runs with `devMode` on, so the markers never ship there; on a staging or preview environment with `devMode` on they are harmless names, but keep marked output out of `{% cache %}` and static caches, and clear caches after restoring a development database. The helper is a template the project owns: copy it into `templates/_boilerplate/_partials/prototype-marker.twig`.

```twig static-reference-helper
{#- =========================================================================
   Prototype Marker
   Prints the prototype's data-component and data-variant attributes for a
   component's root element while devMode is on, and nothing when it is off.
   Props: component (string), variant (string, optional).
   ========================================================================= -#}
{%- if craft.app.config.general.devMode and (component ?? null) -%}
    {{- attr({ data: { component: component, variant: (variant ?? null) ?: null } }) -}}
{%- endif -%}
```

Include it inside the root element's opening tag, with the component name and, when the component has one, its variant:

```twig
<article{{ include('_boilerplate/_partials/prototype-marker.twig', { component: 'card', variant: 'featured' }, with_context = false) }} class="{{ classes.implode(' ') }}">
```

`include()` with `with_context = false` is the function form of `{% include ... only %}`. The markers replace any hand-written `data-component` and `data-variant` pair on the root, so drop the hand-written one, or the element ends up with a duplicate attribute. The variant is optional: without it only `data-component` is printed, and a missing or empty component name prints nothing. A component whose root is a `{% tag %}` takes a hash, not a string, so it parses the markers back into one with `|parseAttr` and merges them; with `devMode` off the parsed hash is empty and nothing is added:

```twig
{%- set markers = ('<i' ~ include('_boilerplate/_partials/prototype-marker.twig', { component: 'button', variant: 'primary' }, with_context = false) ~ '>')|parseAttr -%}

{%- tag element with attributes|merge(markers) -%}
    {{ props.get('text') }}
{%- endtag -%}
```

`|merge` is shallow: a component that sets its own `data` attributes merges them into `markers.data` first.

## What Stays Out

- Prototype-only content, as above.
- Anything the prototype shows but the spec does not ask for: it becomes an open question in the spec, not a template.
- The prototype's own scripts and styles: the site is built in its own stack from the mapping, never by copying the prototype's files.
