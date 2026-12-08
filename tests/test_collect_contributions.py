"""Offline unit tests for scripts/collect_contributions.py (stdlib unittest)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import collect_contributions as cc  # noqa: E402


def _sample_cfg() -> dict:
    return {
        "schema_version": 1,
        "github": {"username": "ROM4n2", "years": [2026]},
        "gitlab": {"host": "gitlab.com", "username": "beianderen"},
        "pypi_packages": [
            {"package": "mock-drift", "repo": "ROM4n2/mock-drift"},
            {"package": "de-topo-syntax", "repo": "ROM4n2/de-topo-syntax"},
            {"package": "py-tier-guard", "repo": "ROM4n2/py-tier-guard"},
        ],
        "mirror_links": [
            {
                "github_repo": "modernc-org/sqlite",
                "gitlab_project": "cznic/sqlite",
                "note": "Official GitHub mirror of gitlab.com/cznic/sqlite",
            }
        ],
        "historical_upstreams": [
            {
                "upstream_repo": "qingjian-team/qingjian",
                "fallback_fork": "ROM4n2/qingjian",
                "language": "Rust",
                "summary": "Upstream unavailable (404); 26 commits preserved in fork.",
            }
        ],
        "tracked_issue_resolutions": [
            {
                "issue_repo": "golang/go",
                "issue_number": 83044,
                "fix_repo": "golang/mobile",
                "fix_commit": "1141fba1",
                "cl_url": "https://go.dev/cl/865744",
                "note": "Adopted Option 1",
            }
        ],
        "project_groups": [
            {"key": "core_systems", "title": "Core Systems", "note": "", "repos": ["ROM4n2/agent-runtime"]},
            {"key": "standalone_libraries", "title": "Libraries", "note": "", "repos": ["ROM4n2/mock-drift", "ROM4n2/py-tier-guard"]},
            {"key": "legacy_phasing_out", "title": "Legacy / Phasing Out", "note": "Superseded by native multimodal.", "repos": ["ROM4n2/blind-llm-eyes"]},
        ],
    }


def _sample_gh_prs() -> list[dict]:
    return [
        {
            "repo": "modernc-org/sqlite",
            "number": 20,
            "title": "vec/patches.go: document BLOB encoding",
            "url": "https://github.com/modernc-org/sqlite/pull/20",
            "status": "merged",
            "created_at": "2026-12-07T16:00:00Z",
            "merged_at": "2026-12-07T17:56:00Z",
            "additions": 32,
            "deletions": 0,
            "changed_files": 3,
            "language": "Go",
            "repo_stars": 143,
        },
        {
            "repo": "google/adk-go",
            "number": 1990,
            "title": "fix(llminternal): keep live tool responses",
            "url": "https://github.com/google/adk-go/pull/1990",
            "status": "open",
            "created_at": "2026-10-28T03:03:00Z",
            "merged_at": None,
            "additions": 501,
            "deletions": 20,
            "changed_files": 2,
            "language": "Go",
            "repo_stars": 9059,
        },
    ]


def _sample_gh_repos_and_history() -> dict:
    return {
        "own_repos": [
            {"full_name": "ROM4n2/ROM4n2", "fork": False, "archived": False, "html_url": "https://github.com/ROM4n2/ROM4n2"},
            {"full_name": "ROM4n2/agent-runtime", "fork": False, "archived": False, "language": "Go", "html_url": "https://github.com/ROM4n2/agent-runtime"},
            {"full_name": "ROM4n2/mock-drift", "fork": False, "archived": False, "language": "Python", "html_url": "https://github.com/ROM4n2/mock-drift"},
            {"full_name": "ROM4n2/py-tier-guard", "fork": False, "archived": False, "language": "Python", "html_url": "https://github.com/ROM4n2/py-tier-guard"},
            {"full_name": "ROM4n2/blind-llm-eyes", "fork": False, "archived": False, "language": "Go", "html_url": "https://github.com/ROM4n2/blind-llm-eyes"},
            {"full_name": "ROM4n2/qingjian", "fork": True, "archived": False, "language": "Rust", "html_url": "https://github.com/ROM4n2/qingjian"},
        ],
        "historical_upstreams": [
            {
                "upstream_repo": "qingjian-team/qingjian",
                "upstream_available": False,
                "fallback_fork": "ROM4n2/qingjian",
                "fallback_url": "https://github.com/ROM4n2/qingjian",
                "language": "Rust",
                "commit_count": 26,
                "earliest_date": "2026-10-12T12:02:11Z",
                "latest_date": "2026-10-30T15:03:35Z",
                "summary": "Upstream unavailable (404).",
                "sample_commits": [],
            }
        ],
        "issue_resolutions": [
            {
                "issue_repo": "golang/go",
                "issue_number": 83044,
                "fix_repo": "golang/mobile",
                "commit_sha": "1141fba1",
                "cl_url": "https://go.dev/cl/865744",
                "note": "Adopted Option 1",
            }
        ],
    }


def _sample_gh_data() -> dict:
    data = {
        "profile": {"login": "ROM4n2", "name": "Haoyu Xi", "html_url": "https://github.com/ROM4n2"},
        "graphql": {
            "pinnedItems": {"nodes": [{"nameWithOwner": "ROM4n2/agent-runtime"}]},
            "y2026": {
                "totalCommitContributions": 100,
                "totalPullRequestContributions": 10,
                "totalIssueContributions": 2,
                "totalPullRequestReviewContributions": 3,
                "commitContributionsByRepository": [
                    {"repository": {"nameWithOwner": "ROM4n2/agent-runtime"}, "contributions": {"totalCount": 50}},
                ],
            },
        },
        "years": [2026],
        "external_prs": _sample_gh_prs(),
        "own_prs_summary": {"ROM4n2/agent-runtime": {"merged": 10, "open": 0, "closed": 0}},
        "external_issues": [
            {
                "platform": "github",
                "repo": "golang/go",
                "number": 83044,
                "title": "cmd/gomobile default androidapi",
                "url": "https://github.com/golang/go/issues/83044",
                "state": "closed",
                "state_reason": "completed",
                "created_at": "2026-11-13T09:54:00Z",
            }
        ],
        "external_reviews": [
            {
                "platform": "github",
                "repo": "google/adk-go",
                "number": 1903,
                "title": "fix(llminternal): sender goroutine",
                "url": "https://github.com/google/adk-go/pull/1903",
                "pr_status": "merged",
                "pr_merged_at": "2026-11-07T13:38:00Z",
                "review_states": ["APPROVED", "CHANGES_REQUESTED"],
                "last_reviewed_at": "2026-10-20T05:23:00Z",
            }
        ],
    }
    data.update(_sample_gh_repos_and_history())
    return data


def _sample_gl_data() -> dict:
    return {
        "profile": {"username": "beianderen", "name": "Haoyu Xi", "web_url": "https://gitlab.com/beianderen", "host": "gitlab.com"},
        "merge_requests": [
            {
                "iid": "46",
                "title": "linux/amd64: avoid legacy SYS_lstat/SYS_stat",
                "state": "merged",
                "mergedAt": "2026-12-07T13:32:20Z",
                "createdAt": "2026-12-07T12:47:28Z",
                "webUrl": "https://gitlab.com/cznic/libc/-/merge_requests/46",
                "project": {"fullPath": "cznic/libc", "visibility": "public", "starCount": 24},
                "diffStatsSummary": {"additions": 271, "deletions": 10, "fileCount": 3},
            }
        ],
        "issues": [
            {
                "platform": "gitlab",
                "repo": "cznic/libc",
                "number": 68,
                "title": "_fstatat_kstat uses legacy SYS_lstat",
                "url": "https://gitlab.com/cznic/libc/-/work_items/68",
                "state": "closed",
                "state_reason": None,
                "created_at": "2026-12-07T12:47:12Z",
            }
        ],
    }


class CollectContributionsTest(unittest.TestCase):
    def test_snapshot_merges_and_annotates_mirror_without_dedupe_leak(self):
        cfg = _sample_cfg()
        pypi = [
            {"package": "mock-drift", "repo": "ROM4n2/mock-drift", "version": "0.2.0", "url": "https://pypi.org/project/mock-drift/"},
            {"package": "py-tier-guard", "repo": "ROM4n2/py-tier-guard", "version": "0.1.0", "url": "https://pypi.org/project/py-tier-guard/"},
        ]
        snap = cc.build_snapshot(cfg, _sample_gh_data(), _sample_gl_data(), pypi, "2026-12-08T06:00:00Z")
        merged = snap["upstream"]["merged_prs_mrs"]
        self.assertEqual(len(merged), 2)
        self.assertEqual([m["repo"] for m in merged], ["modernc-org/sqlite", "cznic/libc"])
        self.assertEqual(merged[0]["mirror"]["gitlab_project"], "cznic/sqlite")
        self.assertEqual(len(snap["upstream"]["open_prs_mrs"]), 1)
        self.assertEqual(len(snap["upstream"]["accepted_issues"]), 2)
        self.assertEqual(snap["summary"]["merged_upstream_prs_mrs"], len(merged))
        self.assertEqual(snap["summary"]["open_upstream_prs_mrs"], 1)
        self.assertEqual(snap["summary"]["active_original_repos"], 4)

    def test_split_github_prs_separates_own_and_external(self):
        items = [
            {"repository_url": "https://api.github.com/repos/ROM4n2/DeLector", "state": "closed", "pull_request": {"merged_at": "2026-11-01T00:00:00Z"}},
            {"repository_url": "https://api.github.com/repos/r0x0r/pywebview", "state": "open", "pull_request": {}},
        ]
        ext, own = cc._split_github_prs(items, "ROM4n2")
        self.assertEqual(len(ext), 1)
        self.assertEqual(own["ROM4n2/DeLector"]["merged"], 1)

    def test_historical_upstream_404_and_non_404_failure(self):
        cfg = _sample_cfg()
        commits = [
            {"sha": "8fd2de3e1111", "commit": {"author": {"date": "2026-10-30T07:03:35Z"}, "message": "feat: mix"}},
            {"sha": "3a7180e31111", "commit": {"author": {"date": "2026-10-12T12:02:11Z"}, "message": "fix: model"}},
        ]
        hist = cc._collect_historical_upstreams(cfg, "ROM4n2", lambda cmd: commits, lambda cmd: (False, None))
        self.assertFalse(hist[0]["upstream_available"])
        self.assertEqual(hist[0]["commit_count"], 2)
        self.assertEqual(hist[0]["fallback_fork"], "ROM4n2/qingjian")

        with patch.object(subprocess, "run") as mock_run:
            mock_run.return_value = subprocess.CompletedProcess(["gh"], 1, "", "HTTP 502 Bad Gateway")
            with self.assertRaises(cc.CollectionError):
                cc.run_cmd_optional_404(["gh", "api", "/repos/qingjian-team/qingjian"])

    def test_error_classes_on_cli_failure_mismatch_and_search_cap(self):
        with patch.object(subprocess, "run") as mock_run:
            mock_run.return_value = subprocess.CompletedProcess(["gh"], 1, "", "auth required")
            with self.assertRaises(cc.CollectionError):
                cc.run_cmd_json(["gh", "api", "/users/ROM4n2"])

        with patch.object(subprocess, "run") as mock_run:
            mock_run.return_value = subprocess.CompletedProcess(["gh"], 0, "{bad json", "")
            with self.assertRaises(cc.CollectionError):
                cc.run_cmd_json(["gh", "api", "/users/ROM4n2"])

        with self.assertRaises(cc.CollectionError):
            cc.collect_gitlab(_sample_cfg(), runner=lambda cmd: {"username": "someone-else"})

        with self.assertRaises(cc.CollectionError):
            cc._paginate_github_search("/search/issues?q=test", runner=lambda cmd: {"total_count": 1001, "items": []})

    def test_collect_pypi_attaches_metadata_to_own_repos(self):
        def fake_fetch(url: str, timeout: int) -> dict:
            pkg = url.split("/pypi/", 1)[1].split("/", 1)[0]
            return {
                "info": {"version": "0.1.0", "summary": f"Summary for {pkg}", "requires_python": ">=3.11"},
                "releases": {"0.1.0": [{"upload_time_iso_8601": "2026-12-08T01:00:00Z"}]},
            }

        cfg = _sample_cfg()
        pypi = cc.collect_pypi(cfg, fetcher=fake_fetch)
        self.assertEqual(len(pypi), 3)
        snap = cc.build_snapshot(cfg, _sample_gh_data(), _sample_gl_data(), pypi, "2026-12-08T06:00:00Z")
        libs = next(g for g in snap["own_projects"]["groups"] if g["key"] == "standalone_libraries")
        by_name = {r["full_name"]: r for r in libs["repos"]}
        self.assertEqual(by_name["ROM4n2/py-tier-guard"]["pypi"]["version"], "0.1.0")
        self.assertEqual(snap["summary"]["pypi_packages"], 3)

    def test_render_markdown_and_cli_render_check_modes(self):
        cfg = _sample_cfg()
        pypi = [{"package": "py-tier-guard", "repo": "ROM4n2/py-tier-guard", "version": "0.1.0", "url": "https://pypi.org/project/py-tier-guard/"}]
        snap = cc.build_snapshot(cfg, _sample_gh_data(), _sample_gl_data(), pypi, "2026-12-08T06:00:00Z")
        md_one = cc.render_markdown(snap)
        md_two = cc.render_markdown(snap)
        self.assertEqual(md_one, md_two)
        self.assertIn("## Upstream Contributions — Merged PRs & MRs", md_one)
        self.assertIn("## Upstream Contributions — In Review (Open)", md_one)
        self.assertIn("ROM4n2/qingjian", md_one)
        self.assertIn("HTTP 404", md_one)
        self.assertIn("Legacy / Phasing Out", md_one)
        self.assertIn("ROM4n2/blind-llm-eyes", md_one)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            json_path = root / "contributions.json"
            md_path = root / "contributions.md"
            json_path.write_text(json.dumps(snap), encoding="utf-8")
            self.assertEqual(cc.main(["--check", "--json-out", str(json_path), "--md-out", str(md_path)]), 1)
            self.assertEqual(cc.main(["--render-only", "--json-out", str(json_path), "--md-out", str(md_path)]), 0)
            self.assertEqual(cc.main(["--check", "--json-out", str(json_path), "--md-out", str(md_path)]), 0)
            md_path.write_text("stale content\n", encoding="utf-8")
            self.assertEqual(cc.main(["--check", "--json-out", str(json_path), "--md-out", str(md_path)]), 1)


if __name__ == "__main__":
    unittest.main()
