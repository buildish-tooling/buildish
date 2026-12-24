---
title: Hugo Helpers
linkTitle: Hugo Helpers
weight: 20
description: Buildish-specific Hugo shortcodes and partials used by page authors and site maintainers.
---

<!--
Copyright 2026 The Buildish Authors

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
-->

This page documents the Buildish-specific Hugo helpers used by component page
authors and by maintainers of the Buildish site renderer.

Hugo shortcode and partial templates are hard to read in many IDEs because they
are HTML files with Go template syntax and little useful highlighting. Treat this
page as the user-facing contract. The template comments are only implementation
notes.

## Choosing a helper

Use `buildish-button` when the page author knows the target page and can write a
normal Markdown link. This keeps the target visible to the site-pipeline source
link checker.

Use `buildish-component-version` or `buildish-component-release` for release
values in prose or code, such as a version or a pinned commit.

Use `buildish-component-link` when the target is generated from component or
release metadata. Examples are the current component overview page, development
docs, release docs, the source repository URL, and a repository file at the
page's source ref.

Do not use a generated component link for an ordinary sibling page such as
`getting-started/`. Write the link in Markdown and wrap it with
`buildish-button` if it should look like a button.

## Shared appearance values

Both link shortcodes support the same `appearance` values:

| Value | Result |
| --- | --- |
| `link` | Plain link, no button classes. |
| `primary` | Primary button. |
| `secondary` | Secondary button. |
| `outline-primary` | Outline primary button. |
| `outline-secondary` | Outline secondary button. |

The shared mapping lives in the `buildish-link-appearance-class.html` partial.

## `buildish-button`

`buildish-button` styles one authored link as a button.

Use this when you want a button that points to a page target written directly in
the Markdown source:

```md
{{</* buildish-button appearance="primary" */>}}
[Get started](getting-started/)
{{</* /buildish-button */>}}
```

The shortcode body must render to exactly one link. These are valid bodies:

```md
[Get started](getting-started/)
```

```md
<a href="getting-started/">Get started</a>
```

Do not pass the link target as a shortcode attribute. This would hide the target
from the site-pipeline source link checker. The checker can see Markdown links in
the shortcode body, but it does not understand Hugo shortcode attributes.

Use angle-delimited shortcode syntax, not percent-delimited syntax:

```md
{{</* buildish-button appearance="primary" */>}}
[Get started](getting-started/)
{{</* /buildish-button */>}}
```

Do not use this form:

```md
{{%/* buildish-button appearance="primary" */%}}
[Get started](getting-started/)
{{%/* /buildish-button */%}}
```

With the current Goldmark raw HTML policy, the percent-delimited form sends the
shortcode output back through Markdown rendering and can strip or flatten the
button HTML.

### Attributes

| Attribute | Required | Default | Description |
| --- | --- | --- | --- |
| `appearance` | no | `primary` | Visual style. See shared appearance values above. |

## `buildish-component-link`

`buildish-component-link` renders a link whose target is derived from staged
component metadata, staged release metadata, or repository metadata.

Use this shortcode for targets that should move with the component publication
model rather than with the authored page location.

### Overview link

Link to the current component landing page:

```md
{{</* buildish-component-link kind="overview" label="Overview" appearance="secondary" */>}}
```

### Development docs link

Link to unreleased development docs:

```md
{{</* buildish-component-link kind="development" label="Developer Docs (unreleased)" appearance="primary" */>}}
```

Development docs are not release documentation. Use this kind only when the
page is intentionally pointing to unreleased content.

### Latest release docs link

Link to the latest released docs:

```md
{{</* buildish-component-link kind="docs" label="Read docs" appearance="primary" */>}}
```

`kind="docs"` means release docs. It does not mean development docs.

If no release exists, this target cannot be resolved unless `optional="true"` is
set.

### Exact release docs link

Link to a specific release version:

```md
{{</* buildish-component-link kind="release" version="1.2.3" label="Release 1.2.3 docs" */>}}
```

### Release-line docs link

Link to the latest release in a release line:

```md
{{</* buildish-component-link kind="release" releaseLine="1.1" label="1.1 docs" */>}}
```

The aliases `line` and `release-line` are also accepted, but `releaseLine` is the
preferred spelling.

### Source repository link

Link to the component source repository:

```md
{{</* buildish-component-link kind="source" label="Browse source" appearance="outline-secondary" */>}}
```

If the repository URL is missing, `kind="source"` behaves as optional by default
and emits no link.

### Repository file link

Link to a file in the page's source repository, at the ref the page was rendered
from:

```md
{{</* buildish-component-link kind="source-file" path="legal/github/NOTICE" label="notices" */>}}
```

Development docs link to the development branch. Release docs link to the
recorded release commit, so the target keeps matching that release after
`main` changes. Use this for repository files that do not publish as site
pages, such as license and notice files. Link to site pages with relative
Markdown links instead.

Use `kind="source-file"` only for content that differs between releases, such
as license inventories, notices or version-specific configuration. Link
project-wide policy, such as contribution guidelines, the code of conduct or the
security policy, with a plain Markdown link to the development branch, for
example `https://github.com/<org>/<repo>/blob/main/CONTRIBUTING.md`. Readers of
older release docs should see the current policy, not the policy as it was at
that release.

`path` is relative to the repository root. It must not start with `/` or
contain empty, `.` or `..` segments, backslashes, `?` or `#`; invalid paths fail
the build. The repository and ref come from the page's source provenance, not
from the component repository used by `kind="source"`, and only HTTPS
github.com repositories are supported. If the page has no supported source
provenance, the build fails unless `optional="true"` is set.

The default label is the path. The site-pipeline source link checker does not
check that the file exists at that ref.

Labels are plain text, so Markdown code spans in `label` are not rendered. Set
`code="true"` to render the label as inline code, for example for file names in
a table:

```md
{{</* buildish-component-link kind="source-file" path="release-config.yaml" code="true" */>}}
```

A directory path also works; GitHub redirects the generated `blob` URL to the
directory's `tree` view.

### Attributes

| Attribute | Required | Default | Description |
| --- | --- | --- | --- |
| `kind` | no | `docs` | Link target kind. Supported values are `overview`, `development`, `docs`, `release`, `source`, and `source-file`. |
| `path` | for `source-file` | empty | Repository-relative file path for `kind="source-file"`. |
| `label` | no | depends on `kind` | Link text. Overrides the default label. |
| `code` | no | `false` | If `true`, render the link text as inline code. |
| `appearance` | no | `link` | Visual style. See shared appearance values above. |
| `optional` | no | `false` | If `true`, emit nothing when the target cannot be resolved. |
| `version` | for some `release` links | `latest` | Release version selector. Use an exact version such as `1.2.3` or `latest`. |
| `releaseLine` | no | empty | Select the latest release in a release line, for example `1.1`. |
| `line` | no | empty | Alias for `releaseLine`. |
| `release-line` | no | empty | Alias for `releaseLine`. |

## `buildish-component-version`

Render the latest published version as plain text, for example in a dependency
declaration or installation command:

```md
{{</* buildish-component-version */>}}
{{</* buildish-component-version releaseLine="0.2" */>}}
```

With no attributes, this selects the component's `latestStable` version.
The optional `releaseLine` attribute selects that line's `latest` version.
The selected version must have a published docs route; missing releases fail the
build. These shortcodes work in sibling components' authored pages and docs when
rendered by this aggregate Hugo site. They are not expanded in repository
READMEs or by other Markdown renderers.

Use `buildish-component-link` for generated links to those releases. Its targets
are concrete versioned docs URLs.

### Moving release URLs

For released components, the aggregate Hugo site generates these landing URLs:

- `/components/<component>/latest/` redirects to the designated latest stable
  release's docs root.
- `/components/<component>/releases/<line>/latest/` redirects to the designated
  latest release in that line.

For example, `/components/mammoth-cache/releases/0.1/latest/` tracks the latest
published Mammoth Cache 0.1 docs. New versions and release lines are picked up
from component metadata on the next site build; no version pins are added to the
aggregate catalog. Hidden, withdrawn, and unavailable docs targets do not get
moving URLs, and there is no fallback to development docs or an older release.

These are static HTML redirects with immediate refresh, canonical targets, and
fallback links. They are omitted from navigation, search, and sitemaps. They
redirect the landing URL only; paths below `latest/` are not rewritten.
Component-wide moving URLs require a single artifact, so components with multiple
artifacts do not acquire an ambiguous default.

Moving URLs are generated during Hugo rendering, after Site Pipeline source-link
validation. Use `buildish-component-link` for metadata-derived links within site
content; full public moving URLs are suitable for external links such as
repository READMEs.

## `buildish-component-releases`

`buildish-component-releases` renders a compact release summary for the current
component.

Use it on a component landing page when the page should show the latest stable
version and known release lines:

```md
{{</* buildish-component-releases heading="Release lines" optional="true" */>}}
```

If no release metadata exists and `optional` is not `true`, the shortcode fails
the Hugo build.

### Attributes

| Attribute | Required | Default | Description |
| --- | --- | --- | --- |
| `heading` | no | empty | Optional heading rendered above the release list. |
| `optional` | no | `false` | If `true`, emit nothing when no release metadata exists. |

## `buildish-component-release`

`buildish-component-release` renders one detail of the release the current page
belongs to, for example a pinned GitHub Actions reference in a workflow snippet:

```md
- uses: example/action@{{</* buildish-component-release field="gitHubActionsRef" */>}}
```

On a released or candidate page this renders the release commit and tag, such as
`8758a99a06b084baa85620510280595c4cfa4f1a # v0.8.1`. On other pages, such as
development docs, it renders a literal placeholder such as `<release-sha>`. A
version there would suggest the snippet matches a release when it may not.
Missing values never fail the build; they also render the placeholder.

The shortcode also works inside fenced code blocks. Its output is HTML-escaped,
so placeholders stay visible there.

| `field` | Value | Default placeholder |
| --- | --- | --- |
| `commitSha` | Full commit SHA the release tag resolves to | `<release-sha>` |
| `tag` | Release tag | `<release-tag>` |
| `releaseLine` | Release-line key | `<release-line>` |
| `publicationState` | Publication state, such as `published` | `<publication-state>` |
| `publishedAt` | Publication timestamp | `<published-at>` |
| `gitHubActionsRef` | `<commitSha> # <tag>`, only when both are known | `<release-sha>` |

Values come from the page's `pipeline.page.version` metadata first, then from the
matching entry in `data/releases.json` or `data/candidates.json`. Pages staged by
older Site Pipeline versions lack `version.commitSha`; for them a full commit SHA
in `pipeline.page.source.viewRef` is used. That equals the release commit only
when the docs were exported from that commit.

### Attributes

| Attribute | Required | Default | Description |
| --- | --- | --- | --- |
| `field` | yes | none | One of the fields above. Any other value fails the build. |
| `fallback` | no | none | `latest-stable` resolves the component's latest stable release on pages that do not belong to a release. |
| `placeholder` | no | per field | Text rendered when the value is unknown. |

## Partials

Partials are implementation helpers used by layouts and shortcodes. Page authors
normally do not call them directly.

## Layout partials

These partials are called by page layouts or by other partials. They are not
intended for direct use from authored Markdown.

### `buildish-page-indexable.html`

Returns whether a page belongs in search results. The robots meta tag,
`sitemap.xml`, and the site search index all use it. See
[Search indexing](../#search-indexing) for the policy.

### `buildish-pipeline-icon.html`

Renders the inline SVG Buildish icon. Used by the navbar and other branded
surfaces.

### `breadcrumb.html`

Overrides the Docsy breadcrumb renderer. It uses pipeline-derived titles and
hides the generic `/components/` crumb on component pages.

### `buildish-component-context.html`

Builds the normalized component context for the current staged page. The context
contains component metadata, publication paths, docs menu items, release menu
items, repository URL, and component landing-page detection.

Used by navigation layouts, sidebars, and component-aware shortcodes.

### `buildish-component-release-details.html`

Resolves the release a page belongs to, or the component's latest stable release
when the caller asks for that fallback. Returns the release fields used by
`buildish-component-release`.

### `buildish-link-appearance-class.html`

Maps the shared `appearance` attribute values to CSS classes. This keeps
`buildish-button` and `buildish-component-link` visually consistent.

### `buildish-embedded-metadata.html`

Emits Open Graph, Twitter, and schema metadata using the same title and
description fallback rules as the visible page.

### `buildish-ordered-component-pages.html`

Orders component landing pages by the staged `data/components.json` aggregate.
This is used by the components index because Hugo page weights alone do not see
the cross-component catalog order.

### `buildish-resolved-description.html`

Returns the best available description for a page. It prefers authored
description, then pipeline-derived description, then site description.

### `buildish-resolved-title.html`

Returns the best available title for a page. It prefers authored title or link
title, then pipeline-derived title, then site title.

### `favicons.html`

Adds Buildish favicon and web-app icon links.

### `head.html`

Extends the Docsy head partial with Buildish-specific metadata and assets.

### `navbar.html`

Renders the main navbar. On component pages it adds component-aware Docs,
Releases, and Source entries while preserving global site navigation.

### `section-index.html`

Overrides the section index renderer so staged component pages can use
pipeline-derived titles and descriptions.

### `sidebar.html`

Chooses the sidebar root. Static component pages get the static component tree.
Versioned docs pages get the version-specific docs tree.

### `sidebar-tree.html`

Renders the chosen sidebar tree and filters versioned docs roots out of static
component sidebars.

### `sidebar-version-context.html`

Renders the version context block in the left sidebar for versioned docs. It also
renders the prominent link back to the component landing page.

### `version-banner.html`

Renders the main content warning banner for development docs, release candidates,
withdrawn releases, unsupported releases, and limited-maintenance releases.
Released docs also link to the latest patch in their release line and the latest
stable release when those differ. Update notices use the component's designated
latest versions and only link to available published docs pages.

### `buildish-component-context.html` and release data

Release-aware helpers currently rely on staged route and component aggregates.
That means generated release links are only available when site-pipeline has
staged release route metadata for the component.
