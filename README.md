# Sunobe

![Sunobe](docs/assets/sunobe-hero.jpg)

**Sunobe** (素延べ) — the drawn-out bar every blade starts as.

Shared lint / test / build / review / mirror (GitHub) and publish / deploy
(GitLab). Same slug on any SCM: `sunobe`. Product repos are thin callers.

Pin a **tag** in callers once a family is stable (`go-v1`, `harbor-v1`). `@main`
until then. Do not SHA-pin while tracking `@main`.

## Split

| Where | Jobs | Not |
| --- | --- | --- |
| **GitHub** | `lint`, `test`, `build` (compile only), `review`, `mirror` | Docker/Harbor, cluster apply |
| **GitLab** | `publish` (BuildKit + Harbor), `deploy` (kubectl) | Language tests (already ran on GitHub) |

Do not lint or test twice. Do not wait on mirror, Trivy, or e2e for review.
`wait_for` is the check titles after reusable wrapping (`go / lint, go / test`).
Do not wait on mirror, Trivy, or e2e.

## Names

| File | Purpose |
| --- | --- |
| `go.yml` | golangci-lint, `go test`, `go build` |
| `python.yml` | ruff (+ optional mypy), pytest. No separate build. |
| `rust.yml` | fmt+clippy, `cargo test`. No extra build. |
| `node.yml` | npm lint, test, build |
| `yaml.yml` | yamllint of given paths |
| `lint-k8s.yml` | Hadolint, shellcheck, markdown, yaml, kustomize |
| `lint-gitlab-ci.yml` | GitLab CI duplicate keys |
| `mirror.yml` | Push `main`/`master` (force) and `v*.*.*` tags (no force) to GitLab |
| `sayagaki-review.yml` | Hosted review (`review.yml` is an alias) |
| `gitlab/publish.yml` | Harbor BuildKit |
| `gitlab/deploy.yml` | `kubectl set image` + rollout |
| `.github/actions/push-gitlab-mirror` | git push helper |
| `.github/actions/wait-for-checks` | Poll named checks |
| `.github/actions/sayagaki-review` | Review + GitHub publish |
| `.github/actions/verify-k8s` | Used by `lint-k8s.yml` |

Old `reusable-*` files stay on frozen `DataKnifeAI/github-workflows` for
existing callers. This repo has short names only.

## GitHub caller

Two workflow files (review cannot `needs:` a job in another file; comment
commands must not re-run tests):

`.github/workflows/ci.yml`

```yaml
name: CI
on:
  push:
    branches: [main]
    tags: ['v*.*.*']
  pull_request:

jobs:
  go:
    uses: DataKnifeAI/sunobe/.github/workflows/go.yml@main
  mirror:
    if: >-
      github.event_name == 'push' &&
      (github.ref == 'refs/heads/main' || github.ref == 'refs/heads/master' || startsWith(github.ref, 'refs/tags/v'))
    needs: [go]
    uses: DataKnifeAI/sunobe/.github/workflows/mirror.yml@main
    secrets:
      GITLAB_TOKEN: ${{ secrets.GITLAB_TOKEN }}
    with:
      gitlab_mirror_path: dk-raas/dkai/game-servers/palworld-operator
```

`.github/workflows/review.yml` — copy `docs/examples/sayagaki-review.yml` and set:

```yaml
      wait_for: go / lint, go / test
```

Turn **off** jobs you do not need (`build: false` on Go libraries, `lint: false`
if a language has no linter yet). Ubuntu only. One language version unless the
repo actually needs a matrix.

Freya GitLab CI lint:

```yaml
jobs:
  lint-gitlab-ci:
    uses: DataKnifeAI/sunobe/.github/workflows/lint-gitlab-ci.yml@main
    with:
      path: .gitlab-ci.yml
```

## GitLab caller

Mirror this repo to `dk-raas/dkai/devops/sunobe`, then:

```yaml
include:
  - project: dk-raas/dkai/devops/sunobe
    file: /gitlab/publish.yml
    # add /gitlab/deploy.yml only when this repo applies to a cluster from GitLab

variables:
  IMAGE_NAME: palworld-operator
  # K8S_NAMESPACE / DEPLOYMENT_NAME required for deploy.yml
```

Harbor credentials stay group CI vars on `dk-raas/dkai`. Do not add GitHub
`HARBOR_*` secrets. Game operators usually **publish only**; GitOps applies.
Freya faceless / High Command blue-green stay in-repo until they match
`deploy.yml`.

## Versioning

GitHub is the tag and Release home. Cut `vMAJOR.MINOR.PATCH` on GitHub
(`gh release create v0.50.0`). `mirror.yml` then pushes that tag to GitLab
(no `--force`). GitLab `publish.yml` tags Harbor `:v0.50.0`; `deploy.yml`
(or in-repo deploy) rolls that tag. SHA remains the immutable Harbor digest.

Do **not** mint version tags on GitLab (`v0.$CI_PIPELINE_IID`, Freya
`v0.1.$PIPELINE_IID`). Merge to `main` still publishes the SHA (and optional
`EXTRA_TAG`); SemVer is the GitHub Release.

Callers need `on.push.tags: ['v*.*.*']` plus a mirror `if:` that allows
`refs/tags/v*`. Drop GitLab `release:` jobs only **after** that caller lands,
or Harbor loses version tags.

## Enablement

A repo with product code gets GitHub lint + test + review. Add GitHub **build**
when there is a compile or frontend bundle. Add **mirror** when a GitLab project
exists. Add GitLab **publish** when there is a container. Add **deploy** only
when GitLab (not GitOps) rolls the cluster.

Pages, Dependabot auto-approve, Kind e2e, and private GitHub Free repos stay
local.

## Sayagaki

Copy `docs/examples/sayagaki-review.yml`. Pin `uses:` to `@main` until
`sayagaki-v1`. Set `sayagaki_ref: ${{ vars.SAYAGAKI_REF || 'main' }}` on product
callers (dogfood sayagaki hardcodes `main`). Org secret `SAYAGAKI_API_TOKEN`,
org secret `SAYAGAKI_GH_APP_PRIVATE_KEY`, org variable
`SAYAGAKI_URL=http://sayagaki.sayagaki.svc.cluster.local`.

Review talks to the hosted Sayagaki HTTP API (`POST /v1/review`). Publish talks
to GitHub REST + GraphQL via `sayagaki github-publish`. Comment events use
`github-command`. Do not copy an in-repo `publish-dispatch` job.

## Inputs (k8s lint)

- `hadolint_dockerfile` (default `Dockerfile`)
- `hadolint_dockerfile_secondary` (default empty)
- `hadolint_failure_threshold` (default `error`)
- `markdownlint_config`, `yamllint_config`
- `kustomize_path` (default `deploy`; empty skips)

## License

MIT — see `LICENSE`.
