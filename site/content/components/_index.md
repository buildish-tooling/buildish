---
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
title: Components
description: Choose the Buildish component that matches your build or project workflow.
type: docs
cascade:
  - type: docs
buildish_landing_page: true
---

Choose a component based on the job you need to do:

- **Mammoth Cache** — share and restore Gradle or Maven build caches in GitHub
  Actions.
- **No Gradle Wrapper JAR** — use the Gradle Wrapper without committing its JAR
  to the repository.
- **Site Pipeline** — validate and assemble documentation from several
  repositories for any renderer.
- **Release Tooling** — prepare, verify, and publish releases through an
  explicit provider profile.
- **Website** — develop and render the public Buildish site from Site Pipeline's
  staged output.

Components are released independently, and some have not published a release yet.
Pages under a component's `development/` route are explicitly unreleased and may
change.
