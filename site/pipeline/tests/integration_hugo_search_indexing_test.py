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

"""Render the production indexing policy into robots metadata, sitemap, and search."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SOURCE_ROOT = Path(__file__).resolve().parents[3] / "site"
HUGO = shutil.which("hugo")
BASE_URL = "https://example.test"


@unittest.skipUnless(HUGO, "Hugo is required for search indexing integration tests")
class SearchIndexingIntegrationTest(unittest.TestCase):
    def setUp(self) -> None:
        temp_root = SOURCE_ROOT / "build/tests"
        temp_root.mkdir(parents=True, exist_ok=True)
        temporary = tempfile.TemporaryDirectory(dir=temp_root)
        self.addCleanup(temporary.cleanup)
        self.site = Path(temporary.name)
        for relative in (
            "assets/json/offline-search-index.json",
            "layouts/partials/buildish-page-indexable.html",
            "layouts/partials/head.html",
            "layouts/robots.txt",
            "layouts/sitemap.xml",
        ):
            self.write(relative, (SOURCE_ROOT / relative).read_text())
        # Partials that head.html needs from Docsy or that do not affect indexing.
        for name in (
            "algolia/head.html",
            "buildish-embedded-metadata.html",
            "buildish-resolved-description.html",
            "buildish-resolved-title.html",
            "favicons.html",
            "head-css.html",
            "hooks/head-end.html",
        ):
            self.write(f"layouts/partials/{name}", "")
        self.write(
            "layouts/partials/outputformat.html", '{{ return "html" }}'
        )
        self.write("layouts/partials/td/root-page.html", "{{ return site.Home }}")
        page_layout = '<html><head>{{ partial "head.html" . }}</head></html>'
        self.write("layouts/list.html", page_layout)
        self.write("layouts/single.html", page_layout)
        self.write(
            "layouts/home.html",
            page_layout
            + '{{ $index := resources.Get "json/offline-search-index.json" }}'
            '{{ ($index | resources.ExecuteAsTemplate "search.json" .).Publish }}',
        )
        self.write(
            "hugo.yaml",
            json.dumps(
                {
                    "baseURL": f"{BASE_URL}/",
                    "enableRobotsTXT": True,
                    "disableKinds": ["taxonomy", "term", "RSS"],
                }
            ),
        )
        self.write("content/_index.md", "---\ntitle: Home\n---\n")

    def write(self, relative: str, text: str) -> None:
        path = self.site / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def add_page(
        self,
        path: str,
        *,
        latest: str | None = None,
        version: dict[str, str] | None = None,
        artifacts: list[dict[str, str]] | None = None,
        artifact_key: str = "main",
        **params: object,
    ) -> None:
        if artifacts is None:
            artifacts = [{"key": "main"}]
            if latest:
                artifacts[0]["latestStable"] = latest
        page: dict[str, object] = {"artifactKey": artifact_key}
        if version:
            page["version"] = version
        front_matter = {
            "title": path,
            "pipeline": {"component": {"artifacts": artifacts}, "page": page},
            **params,
        }
        self.write(
            f"content/{path.strip('/')}/_index.md",
            f"---\n{json.dumps(front_matter)}\n---\n",
        )

    def add_release(self, path: str, label: str, latest: str | None, **version: str) -> None:
        self.add_page(
            path, latest=latest, version={"kind": "released", "label": label, **version}
        )

    def assert_indexed(self, expected: dict[str, bool]) -> None:
        result = subprocess.run(  # noqa: S603 - fixed Hugo invocation with disposable fixture paths
            [HUGO, "--source", str(self.site), "--destination", str(self.site / "public")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        sitemap = (self.site / "public/sitemap.xml").read_text()
        self.assertTrue(sitemap.startswith("<?xml "), sitemap[:80])
        search = {
            entry["ref"]
            for entry in json.loads((self.site / "public/search.json").read_text())
        }
        for path, indexed in expected.items():
            with self.subTest(path=path):
                html = (self.site / "public" / path.strip("/") / "index.html").read_text()
                directive = "index, follow" if indexed else "noindex, follow"
                self.assertIn(f'<meta name="robots" content="{directive}">', html)
                self.assertEqual(indexed, f"<loc>{BASE_URL}{path}</loc>" in sitemap)
                self.assertEqual(indexed, path in search)

    def test_released_component_indexes_only_latest_stable_docs(self) -> None:
        self.add_page("/a/", latest="0.10.0")
        self.add_page("/a/development/", latest="0.10.0", version={"kind": "development"})
        self.add_release("/a/releases/0.9.0/", "0.9.0", "0.10.0", publicationState="published")
        # Provider records may omit publicationState for a normal release.
        self.add_release("/a/releases/0.10.0/", "0.10.0", "0.10.0")
        self.add_page(
            "/a/candidates/0.11.0/",
            latest="0.10.0",
            version={"kind": "candidate", "label": "0.11.0"},
        )
        self.assert_indexed(
            {
                "/": True,
                "/a/": True,
                "/a/development/": False,
                "/a/releases/0.9.0/": False,
                "/a/releases/0.10.0/": True,
                "/a/candidates/0.11.0/": False,
            }
        )

    def test_unreleased_component_indexes_development_docs(self) -> None:
        self.add_page("/a/development/", version={"kind": "development"})
        self.add_page("/b/development/", artifacts=[], version={"kind": "development"})
        self.assert_indexed({"/a/development/": True, "/b/development/": True})

    def test_unavailable_releases_and_redirects_are_not_indexed(self) -> None:
        states = ("hidden", "withdrawn", "tombstoned")
        for state in states:
            self.add_release(f"/{state}/", "1.0.0", "1.0.0", publicationState=state)
        self.add_page("/moved/", redirect_url="/")
        self.assert_indexed({f"/{state}/": False for state in states} | {"/moved/": False})

    def test_latest_stable_is_resolved_per_artifact(self) -> None:
        artifacts = [
            {"key": "one", "latestStable": "1.0.0"},
            {"key": "two", "latestStable": "2.0.0"},
        ]
        for key, label in (("one", "1.0.0"), ("two", "1.0.0"), ("two", "2.0.0")):
            self.add_page(
                f"/{key}/{label}/",
                artifacts=artifacts,
                artifact_key=key,
                version={"kind": "released", "label": label},
            )
        self.assert_indexed({"/one/1.0.0/": True, "/two/1.0.0/": False, "/two/2.0.0/": True})

    def test_robots_txt_advertises_sitemap_without_blocking_pages(self) -> None:
        self.assert_indexed({"/": True})
        self.assertEqual(
            f"User-agent: *\nDisallow:\n\nSitemap: {BASE_URL}/sitemap.xml\n",
            (self.site / "public/robots.txt").read_text(),
        )

    def test_site_config_does_not_publish_staged_site_page_copies(self) -> None:
        config = (SOURCE_ROOT / "hugo.yaml").read_text()
        self.assertIn("- source: .stage/content/components\n", config)
        self.assertNotIn("- source: .stage/content\n", config)


if __name__ == "__main__":
    unittest.main()
