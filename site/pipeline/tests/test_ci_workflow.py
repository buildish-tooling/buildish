# Copyright 2026 The Buildish Authors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml
from test_support import SOURCE_REPO_ROOT


class RequiredChecksTests(unittest.TestCase):
    def run_gate(
        self, *, site_changes: bool, native_result: str
    ) -> subprocess.CompletedProcess[str]:
        workflow = yaml.safe_load(
            (SOURCE_REPO_ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        )
        step = workflow["jobs"]["required_checks"]["steps"][0]
        env = os.environ.copy()
        env.update(dict.fromkeys(step["env"], "success"))
        env["SITE_VERIFY_REQUIRED"] = str(site_changes).lower()
        env["SITE_BUILD_NATIVE_RESULT"] = native_result
        bash = shutil.which("bash")
        if bash is None:
            self.skipTest("bash is required to exercise the CI gate")
        return subprocess.run(  # noqa: S603 - execute the checked-in CI gate with fixed test inputs
            [bash, "-eu", "-o", "pipefail", "-c", step["run"]],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_site_changes_require_successful_native_build(self) -> None:
        for result in ("skipped", "failure", "cancelled"):
            with self.subTest(result=result):
                self.assertNotEqual(
                    0, self.run_gate(site_changes=True, native_result=result).returncode
                )

    def test_successful_native_build_passes(self) -> None:
        result = self.run_gate(site_changes=True, native_result="success")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_unrelated_changes_allow_skipped_native_build(self) -> None:
        result = self.run_gate(site_changes=False, native_result="skipped")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)


class ReleasedDocsWorkflowTests(unittest.TestCase):
    def test_shared_build_checks_out_docs_and_uses_publication_profile(self) -> None:
        action = yaml.safe_load(
            (SOURCE_REPO_ROOT / ".github/actions/build-site/action.yml").read_text()
        )
        steps = action["runs"]["steps"]
        for component in ("mammoth-cache", "release-tooling"):
            with self.subTest(component=component):
                checkouts = [
                    step
                    for step in steps
                    if step.get("with", {}).get("ref") == "versioned-docs"
                    and step["with"].get("repository") == f"buildish-tooling/buildish-{component}"
                ]
                self.assertEqual(1, len(checkouts))
                checkout = checkouts[0]
                self.assertEqual(f"buildish-{component}/docs/releases", checkout["with"]["path"])
                self.assertFalse(checkout["with"]["persist-credentials"])
                self.assertFalse(checkout.get("continue-on-error", False))
        for native, check_target, build_target in (
            ("inputs.native == 'true'", "site-check-local", "build-local"),
            ("inputs.native != 'true'", "site-check", "build"),
        ):
            commands = "\n".join(step.get("run", "") for step in steps if step.get("if") == native)
            self.assertIn("SITE_PIPELINE_PROFILE=publication", commands)
            self.assertIn(check_target, commands)
            self.assertIn(build_target, commands)

    def test_native_build_runs_site_tests_against_published_snapshot(self) -> None:
        action = yaml.safe_load(
            (SOURCE_REPO_ROOT / ".github/actions/build-site/action.yml").read_text()
        )
        commands = "\n".join(
            step.get("run", "")
            for step in action["runs"]["steps"]
            if step.get("if") == "inputs.native == 'true'"
        )
        self.assertIn("publish-snapshot-local", commands)
        self.assertIn("test integration-test", commands)
        self.assertLess(
            commands.index("publish-snapshot-local"),
            commands.index("test integration-test"),
        )


class SiteSourceCheckTests(unittest.TestCase):
    def test_checks_every_component_branch_the_site_build_uses(self) -> None:
        action = yaml.safe_load(
            (SOURCE_REPO_ROOT / ".github/actions/build-site/action.yml").read_text()
        )
        built = {
            (step["with"]["repository"], step["with"].get("ref", "main"))
            for step in action["runs"]["steps"]
            if step.get("uses", "").startswith("actions/checkout@")
        }
        script = (SOURCE_REPO_ROOT / ".github/scripts/site-sources-changed.sh").read_text()
        checked = {
            (f"buildish-tooling/{repository}", branch)
            for repository, branch in re.findall(r'^  "(\S+) (\S+)"$', script, re.MULTILINE)
        }
        self.assertEqual(built, checked)

    def run_check(self, state: Path, *, sha: str, checks: str) -> subprocess.CompletedProcess[str]:
        """Run the script with stand-ins for git and gh; every branch is at the same commit."""
        bash = shutil.which("bash")
        if bash is None:
            self.skipTest("bash is required to exercise the source check")
        commands = state.parent / "bin"
        commands.mkdir(exist_ok=True)
        for name, body in (("git", f"printf '%s\\tref\\n' {sha}"), ("gh", checks)):
            command = commands / name
            command.write_text(f"#!{bash}\n{body}\n")
            command.chmod(0o755)
        env = os.environ | {"PATH": f"{commands}{os.pathsep}{os.environ['PATH']}"}
        env.pop("GITHUB_OUTPUT", None)
        script = SOURCE_REPO_ROOT / ".github/scripts/site-sources-changed.sh"
        return subprocess.run(  # noqa: S603 - execute the checked-in script with fixed test inputs
            [bash, str(script), str(state)], env=env, capture_output=True, text=True, check=False
        )

    def test_publishes_new_commits_once(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "state.txt"
            for sha, expected in (("one", "true"), ("one", "false"), ("two", "true")):
                result = self.run_check(state, sha=sha, checks="echo true")
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertIn(f"changed={expected}", result.stdout)

    def test_new_main_commit_waits_for_required_checks(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "state.txt"
            self.run_check(state, sha="one", checks="echo true")
            # Only the `main` branches get a new commit; its checks have not succeeded yet.
            published = state.read_text()
            state.write_text(
                "".join(
                    line.replace(" one", " two") if " versioned-docs " in line else line
                    for line in published.splitlines(keepends=True)
                )
            )
            before = state.read_text()
            result = self.run_check(state, sha="two", checks="echo false")
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertIn("changed=false", result.stdout)
            self.assertEqual(before, state.read_text())

    def test_unreadable_check_results_fail_the_run(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "state.txt"
            self.assertNotEqual(0, self.run_check(state, sha="one", checks="exit 1").returncode)
            self.assertFalse(state.exists())
