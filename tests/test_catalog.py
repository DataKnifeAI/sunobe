"""Catalog contract: short names, no reusable leftovers, sunobe pins."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"
GL = ROOT / "gitlab"
ACTIONS = ROOT / ".github" / "actions"

CANONICAL = (
    "go.yml",
    "python.yml",
    "rust.yml",
    "node.yml",
    "yaml.yml",
    "mirror.yml",
    "review.yml",
    "lint-k8s.yml",
    "lint-gitlab-ci.yml",
    "sayagaki-review.yml",
    "hosted-review.yml",
    "ci.yml",
)

ALIASES = {
    "review.yml": "sayagaki-review.yml",
}


def test_canonical_files_exist() -> None:
    missing = [name for name in CANONICAL if not (WF / name).is_file()]
    assert not missing, missing
    assert (GL / "publish.yml").is_file()
    assert (GL / "deploy.yml").is_file()
    assert (ACTIONS / "push-gitlab-mirror" / "action.yml").is_file()
    assert (ACTIONS / "verify-k8s" / "action.yml").is_file()
    assert (ACTIONS / "sayagaki-review" / "action.yml").is_file()
    assert (ACTIONS / "wait-for-checks" / "action.yml").is_file()


def test_no_reusable_workflow_files() -> None:
    leftover = sorted(p.name for p in WF.glob("reusable-*.yml"))
    assert leftover == [], leftover
    assert not (ACTIONS / "verify-game-server").exists()


def test_aliases_call_canonical() -> None:
    for alias, target in ALIASES.items():
        text = (WF / alias).read_text(encoding="utf-8")
        relative = f"uses: ./.github/workflows/{target}"
        assert relative in text, f"{alias} must call {target} relatively"


def test_language_jobs_named_lint_and_test() -> None:
    for name in ("go.yml", "python.yml", "rust.yml", "node.yml"):
        text = (WF / name).read_text(encoding="utf-8")
        assert "name: lint\n" in text, name
        assert "name: test\n" in text, name


def test_go_and_node_have_build() -> None:
    for name in ("go.yml", "node.yml"):
        text = (WF / name).read_text(encoding="utf-8")
        assert "name: build\n" in text, name
    rust = (WF / "rust.yml").read_text(encoding="utf-8")
    python = (WF / "python.yml").read_text(encoding="utf-8")
    assert "name: build\n" not in rust
    assert "name: build\n" not in python


def test_gitlab_jobs() -> None:
    publish = (GL / "publish.yml").read_text(encoding="utf-8")
    deploy = (GL / "deploy.yml").read_text(encoding="utf-8")
    assert publish.lstrip().startswith("publish:") or "\npublish:" in publish
    assert deploy.lstrip().startswith("deploy:") or "\ndeploy:" in deploy
    assert "moby/buildkit:rootless" in publish
    assert "kubectl" in deploy
    assert "bitnami/kubectl" not in deploy.lower()
    assert "dockerhub/alpine/k8s:" in deploy
    assert "IMAGE_NAME" in publish and "IMAGE_NAME" in deploy
    assert "DOCKER_AUTH_CONFIG" in publish or "HARBOR_USERNAME" in publish
    assert ".docker/config.json" in publish


def test_sayagaki_implementation_stays_in_canonical_file() -> None:
    text = (WF / "sayagaki-review.yml").read_text(encoding="utf-8")
    assert "run:" not in text
    assert "actions/sayagaki-review@main" in text
    assert "wait-for-checks@main" in text


def test_new_flows_pin_sunobe_not_github_workflows() -> None:
    needles = (
        WF / "lint-k8s.yml",
        WF / "mirror.yml",
        WF / "lint-gitlab-ci.yml",
        WF / "sayagaki-review.yml",
        GL / "publish.yml",
        GL / "deploy.yml",
    )
    for path in needles:
        text = path.read_text(encoding="utf-8")
        assert "DataKnifeAI/github-workflows" not in text, path.name
    lint_k8s = (WF / "lint-k8s.yml").read_text(encoding="utf-8")
    mirror = (WF / "mirror.yml").read_text(encoding="utf-8")
    gitlab_ci = (WF / "lint-gitlab-ci.yml").read_text(encoding="utf-8")
    assert "DataKnifeAI/sunobe/.github/actions/verify-k8s@main" in lint_k8s
    assert "DataKnifeAI/sunobe/.github/actions/push-gitlab-mirror@main" in mirror
    assert "DataKnifeAI/sunobe/main/.yamllint-gitlab-ci.yml" in gitlab_ci


def test_mirror_runs_on_main_and_semver_tags() -> None:
    mirror = (WF / "mirror.yml").read_text(encoding="utf-8")
    assert "github.event_name == 'push'" in mirror
    assert "github.ref == 'refs/heads/main'" in mirror
    assert "github.ref == 'refs/heads/master'" in mirror
    assert "startsWith(github.ref, 'refs/tags/v')" in mirror
    ci = (WF / "ci.yml").read_text(encoding="utf-8")
    example = (ROOT / "docs" / "examples" / "ci.yml").read_text(encoding="utf-8")
    assert "v*.*.*" in ci
    assert "v*.*.*" in example


def test_push_gitlab_mirror_does_not_force_tags() -> None:
    action = (ACTIONS / "push-gitlab-mirror" / "action.yml").read_text(
        encoding="utf-8"
    )
    assert 'git push gitlab "$REF:$REF"' in action
    assert 'git push gitlab "HEAD:${REMOTE_BRANCH}" --force' in action
    tag_line = next(
        line.strip()
        for line in action.splitlines()
        if 'git push gitlab "$REF:$REF"' in line
    )
    assert "--force" not in tag_line


def test_catalog_does_not_mint_gitlab_pipeline_iid_tags() -> None:
    needles = (
        "v0.$CI_PIPELINE_IID",
        "FREYA_SEMVER_MAJOR_MINOR",
        "tag_name: 'v0.",
    )
    for path in (
        list(WF.glob("*.yml"))
        + list(GL.glob("*.yml"))
        + list((ROOT / "docs").rglob("*.yml"))
    ):
        text = path.read_text(encoding="utf-8")
        for needle in needles:
            assert needle not in text, f"{path.relative_to(ROOT)} contains {needle}"


if __name__ == "__main__":
    tests = [fn for name, fn in globals().items() if name.startswith("test_")]
    failed = 0
    for fn in tests:
        try:
            fn()
        except Exception as exc:  # noqa: BLE001 — catalog runner prints then exits
            failed += 1
            print(f"FAIL {fn.__name__}: {exc}")
        else:
            print(f"ok   {fn.__name__}")
    raise SystemExit(failed)
