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
title: Security
description: How to report suspected Buildish security vulnerabilities and which releases receive security fixes.
type: docs
weight: 50
---

This policy applies to every Buildish component: Mammoth Cache for Gradle and Apache Maven, Maven Bundles for Gradle, No Gradle Wrapper JAR, Release Tooling, and Site Pipeline. It also covers the Buildish website and shared project infrastructure.

Each component's repository contains a `SECURITY.md` with component-specific details, such as whether the component has published releases and where its threat model lives.

## Report a vulnerability

Report suspected vulnerabilities privately; do not disclose them in public issues, pull requests, or mailing lists.

Send reports to [security@buildish.org](mailto:security@buildish.org).

Include the affected component, its release tag or exact Git revision, reproduction details, impact, and any suggested mitigations to help the report be triaged quickly.

## Supported versions

Only the latest final release of each component is supported. Security fixes are made on the component's development branch and published only in a new release of that component; earlier releases, release lines, and release candidates receive no backported fixes. Before a component reaches 1.0, a fix may require upgrading to a new minor version that includes breaking changes.

Reports against older releases and against unreleased development branches are welcome. Include the release tag or revision so maintainers can check whether the latest release is affected.

## Threat models

Each component maintains its own threat model, versioned with its source. A report is assessed against the threat model in the affected release or revision, not against a later development revision.

Threat models are review aids. Some are still drafts, as noted in the component's `SECURITY.md`. They help maintainers distinguish a component defect from a deployment, dependency, or operator responsibility, but they are not an authoritative severity, advisory, or CVE determination.

Report uncertain cases privately. Maintainers will assess whether the behavior crosses a supported trust boundary and coordinate disclosure when appropriate.
