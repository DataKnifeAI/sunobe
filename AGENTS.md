# Agent instructions

Shared GitHub workflows (lint/test/build/review/mirror) and GitLab
templates (publish/deploy) for DataKnife repositories. Short names; keep
`reusable-*` as aliases. Do not add `run:` steps to `sayagaki-review.yml`.

Follow org defaults: https://github.com/DataKnifeAI/.github/blob/main/AGENTS.md
Shared skills: https://github.com/DataKnifeAI/agent-skills

Do not add vendor-only instruction files (`CLAUDE.md`, `.cursorrules`, Copilot
copies, Cursor `.mdc`).

Human versions are GitHub tags `vMAJOR.MINOR.PATCH`. `mirror.yml` pushes those
tags to GitLab without `--force` and does not retarget GitLab `main`. SHA is the
immutable Harbor digest. Do not mint pipeline-IID tags on GitLab. Callers must
list `on.push.tags: ['v*.*.*']`. Drop leftover GitLab `release:` jobs only after
that caller lands.
