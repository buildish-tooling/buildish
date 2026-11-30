# Copyright 2026 The Buildish Authors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Hugo integration tests for the buildish-component-release shortcode."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


SOURCE_REPO_ROOT = Path(__file__).resolve().parents[3]
LAYOUTS_ROOT = SOURCE_REPO_ROOT / "site" / "layouts"
HUGO = shutil.which("hugo")
SHA = "8758a99a06b084baa85620510280595c4cfa4f1a"
LATEST_SHA = "a1c09c366ac8e35a5d4e95fe070f28b5866e7cc2"
FIELDS = "commitSha tag releaseLine publicationState publishedAt gitHubActionsRef".split()


def page(version: dict | None, source: dict | None = None, *, fallback: str = "") -> str:
    """One staged page that renders every field inside a fenced code block."""

    pipeline_page: dict = {"artifactKey": "test"}
    if version is not None:
        pipeline_page["version"] = version
    if source is not None:
        pipeline_page["source"] = source
    front_matter = {
        "title": "Page",
        "pipeline": {
            "component": {
                "slug": "test",
                "artifacts": [{"key": "test", "latestStable": "0.2.2"}],
            },
            "page": pipeline_page,
        },
    }
    attribute = f' fallback="{fallback}"' if fallback else ""
    lines = "\n".join(
        f'{name}: {{{{< buildish-component-release field="{name}"{attribute} >}}}}'
        for name in FIELDS
    )
    return f"---\n{json.dumps(front_matter)}\n---\n```yaml\n{lines}\n```\n"


@unittest.skipUnless(HUGO, "Hugo is required for template integration tests")
class HugoComponentReleaseIntegrationTest(unittest.TestCase):
    """Render release details for release, legacy and development pages."""

    def render(self, pages: dict[str, str], data: dict[str, list[dict]]) -> dict[str, dict]:
        temp_root = SOURCE_REPO_ROOT / "site/build/tests"
        temp_root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=temp_root) as temp_dir:
            fixture = Path(temp_dir)
            (fixture / "hugo.yaml").write_text(
                "baseURL: https://example.test/\nmarkup:\n  highlight:\n    codeFences: false\n"
            )
            (fixture / "layouts").mkdir()
            (fixture / "layouts/single.html").write_text("{{ .Content }}")
            for folder, name in (
                ("partials", "buildish-component-context.html"),
                ("partials", "buildish-component-release-details.html"),
                ("shortcodes", "buildish-component-release.html"),
            ):
                target = fixture / "layouts" / folder / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(LAYOUTS_ROOT / folder / name, target)
            for name, content in pages.items():
                target = fixture / "content" / f"{name}.md"
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content)
            (fixture / "data").mkdir()
            for name, items in data.items():
                (fixture / "data" / f"{name}.json").write_text(json.dumps({"items": items}))
            result = subprocess.run(  # noqa: S603 - fixed Hugo invocation in a disposable fixture
                [HUGO, "--source", str(fixture), "--destination", str(fixture / "public")],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            rendered = {}
            for name in pages:
                html = (fixture / "public" / name / "index.html").read_text()
                rendered[name] = {
                    field: self.value(html, field) for field in FIELDS
                }
            return rendered

    @staticmethod
    def value(html: str, field: str) -> str:
        start = html.index(f"{field}: ") + len(field) + 2
        return html[start:html.index("\n", start)]

    def test_release_pages_render_their_own_release(self) -> None:
        releases = [
            {
                "componentSlug": "test", "artifactKey": "test", "version": "0.1.2",
                "tag": "v0.1.2", "publishedAt": "2026-11-29T20:16:03Z",
            },
            {
                "componentSlug": "test", "artifactKey": "test", "version": "0.2.2",
                "tag": "v0.2.2", "commitSha": LATEST_SHA, "releaseLine": "0.2",
                "publicationState": "published", "publishedAt": "2026-11-30T09:46:29Z",
            },
        ]
        released = {
            "kind": "released", "label": "0.1.2", "tag": "v0.1.2", "commitSha": SHA,
            "publicationState": "published", "releaseLine": {"key": "0.1"},
        }
        legacy = {k: v for k, v in released.items() if k != "commitSha"}
        rendered = self.render(
            {
                "released": page(released),
                "legacy": page(legacy, {"viewRef": SHA}),
                "tag-ref": page(legacy, {"viewRef": "v0.1.2"}),
            },
            {"releases": releases},
        )
        self.assertEqual(
            rendered["released"],
            {
                "commitSha": SHA, "tag": "v0.1.2", "releaseLine": "0.1",
                "publicationState": "published", "publishedAt": "2026-11-29T20:16:03Z",
                "gitHubActionsRef": f"{SHA} # v0.1.2",
            },
        )
        self.assertEqual(rendered["legacy"], rendered["released"])
        self.assertEqual(rendered["tag-ref"]["commitSha"], "&lt;release-sha&gt;")
        self.assertEqual(rendered["tag-ref"]["gitHubActionsRef"], "&lt;release-sha&gt;")
        self.assertEqual(rendered["tag-ref"]["tag"], "v0.1.2")

    def test_development_pages_render_placeholders_unless_asked_for_latest(self) -> None:
        latest = {
            "componentSlug": "test", "artifactKey": "test", "version": "0.2.2",
            "tag": "v0.2.2", "commitSha": LATEST_SHA, "releaseLine": "0.2",
            "publicationState": "published", "publishedAt": "2026-11-30T09:46:29Z",
        }
        development = {"kind": "development", "label": "main", "ref": "main"}
        source = {"viewRef": SHA}
        rendered = self.render(
            {
                "development": page(development, source),
                "latest": page(development, source, fallback="latest-stable"),
            },
            {"releases": [latest]},
        )
        self.assertEqual(
            rendered["development"],
            {
                "commitSha": "&lt;release-sha&gt;", "tag": "&lt;release-tag&gt;",
                "releaseLine": "&lt;release-line&gt;",
                "publicationState": "&lt;publication-state&gt;",
                "publishedAt": "&lt;published-at&gt;",
                "gitHubActionsRef": "&lt;release-sha&gt;",
            },
        )
        self.assertEqual(rendered["latest"]["gitHubActionsRef"], f"{LATEST_SHA} # v0.2.2")
        self.assertEqual(rendered["latest"]["publishedAt"], "2026-11-30T09:46:29Z")
        unknown = self.render(
            {"latest": page(development, fallback="latest-stable")}, {"releases": []}
        )
        self.assertEqual(unknown["latest"]["tag"], "&lt;release-tag&gt;")


if __name__ == "__main__":
    unittest.main()
