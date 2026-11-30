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

# Security Policy

## Supported Versions

This repository contains the Buildish website and shared project
infrastructure. It is not released; security reports affecting its current
development branch are welcome. Buildish components are released from their own
repositories, each with its own `SECURITY.md`. The project-wide support and
disclosure policy, including which component releases receive security fixes,
is on the Buildish [Security page](https://buildish.org/community/security/).

## Reporting a Vulnerability

Do not open a public issue for a suspected vulnerability. Report it privately to
[security@buildish.org](mailto:security@buildish.org), including the affected
component, impact, and reproduction details where possible.

## Threat Model

The repository contains a development threat-model review aid in
[site/site/docs/threat-model.md](site/site/docs/threat-model.md). It records
proposed security boundaries, scope, trust assumptions, invariants, and triage
guidance, but has not yet been maintainer-ratified as canonical. It is context
for reviewers and automated tooling, not an authoritative severity, advisory,
or CVE decision. Unresolved, inferred, or proposed assumptions in the model
must not be used by themselves to reject a private report.
