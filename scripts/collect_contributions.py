#!/usr/bin/env python3
"""Collect and persist GitHub, GitLab, and PyPI open-source contributions.

Stdlib-only deterministic collector with dependency-injected I/O so every
normalization and rendering rule can be unit-tested offline.

Usage:
    python scripts/collect_contributions.py               # live fetch + write JSON/MD
    python scripts/collect_contributions.py --render-only # re-render MD from JSON
    python scripts/collect_contributions.py --check       # exit 1 if MD is stale
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "data" / "contributions_config.json"
DEFAULT_JSON_OUT = ROOT / "data" / "contributions.json"
DEFAULT_MD_OUT = ROOT / "docs" / "contributions.md"
USER_AGENT = "rom4n2-contributions-collector/1.0"
MAX_SEARCH_CAP = 1000


class CollectionError(RuntimeError):
    """Raised when an upstream CLI, HTTP, or payload invariant fails."""


Runner = Callable[[list[str]], Any]
ProbeRunner = Callable[[list[str]], tuple[bool, Any]]
Fetcher = Callable[[str, int], Any]


def run_cmd_json(cmd: list[str]) -> Any:
    """Execute a CLI command and decode its UTF-8 JSON stdout."""
    proc = subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()[:300]
        raise CollectionError(f"Command failed ({proc.returncode}): {' '.join(cmd[:4])}: {err}")
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise CollectionError(f"Invalid JSON from {' '.join(cmd[:4])}: {exc}") from exc


def run_cmd_optional_404(cmd: list[str]) -> tuple[bool, Any]:
    """Probe an endpoint where HTTP 404 is an expected state; fail on other errors."""
    proc = subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if proc.returncode == 0:
        try:
            return True, json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            raise CollectionError(f"Invalid JSON from {' '.join(cmd[:4])}: {exc}") from exc
    err = (proc.stderr or proc.stdout or "").strip()
    if "HTTP 404" in err or "Not Found" in err:
        return False, None
    raise CollectionError(f"Probe failed ({proc.returncode}): {' '.join(cmd[:4])}: {err[:300]}")


def fetch_url_json(url: str, timeout: int = 15) -> Any:
    """Fetch a JSON document over HTTPS using stdlib urllib."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError) as exc:
        raise CollectionError(f"HTTP JSON fetch failed for {url}: {exc}") from exc


def _paginate_github_search(query: str, runner: Runner) -> list[dict[str, Any]]:
    """Paginate a GitHub Search API query explicitly without --paginate."""
    items: list[dict[str, Any]] = []
    for page in range(1, 11):
        sep = "&" if "?" in query else "?"
        res = runner(["gh", "api", f"{query}{sep}per_page=100&page={page}"])
        if not isinstance(res, dict) or "items" not in res:
            raise CollectionError(f"Unexpected GitHub search response for {query}")
        total = int(res.get("total_count", 0))
        if total > MAX_SEARCH_CAP:
            raise CollectionError(f"GitHub search total_count={total} exceeds cap {MAX_SEARCH_CAP}")
        batch = res["items"]
        items.extend(batch)
        if len(batch) < 100 or len(items) >= total:
            break
    return items


def _paginate_github_list(path: str, runner: Runner) -> list[dict[str, Any]]:
    """Paginate a GitHub REST list endpoint explicitly by page number."""
    items: list[dict[str, Any]] = []
    for page in range(1, 51):
        sep = "&" if "?" in path else "?"
        batch = runner(["gh", "api", f"{path}{sep}per_page=100&page={page}"])
        if not isinstance(batch, list):
            raise CollectionError(f"Expected list from GitHub path {path}")
        items.extend(batch)
        if len(batch) < 100:
            break
    return items


def _build_github_graphql_query(username: str, years: list[int]) -> str:
    year_blocks = []
    for yr in years:
        year_blocks.append(
            f'y{yr}: contributionsCollection(from: "{yr}-01-01T00:00:00Z", '
            f'to: "{yr}-12-31T23:59:59Z") {{ '
            "totalCommitContributions totalPullRequestContributions "
            "totalIssueContributions totalPullRequestReviewContributions "
            "commitContributionsByRepository(maxRepositories: 50) { "
            "repository { nameWithOwner isPrivate } contributions { totalCount } } }"
        )
    return (
        f'{{ user(login: "{username}") {{ '
        "pinnedItems(first: 6) { nodes { ... on Repository { "
        "nameWithOwner stargazerCount primaryLanguage { name } description } } } "
        "repositoriesContributedTo(first: 100, includeUserRepositories: false, "
        "contributionTypes: [COMMIT, PULL_REQUEST, ISSUE, PULL_REQUEST_REVIEW]) { "
        "totalCount nodes { nameWithOwner stargazerCount primaryLanguage { name } "
        "description isPrivate isFork isArchived } } "
        + " ".join(year_blocks)
        + " } }"
    )


def _extract_repo_name(issue_item: dict[str, Any]) -> str:
    repo_url = issue_item.get("repository_url", "")
    if "/repos/" in repo_url:
        return repo_url.split("/repos/", 1)[-1]
    return ""


def _split_github_prs(
    pr_items: list[dict[str, Any]], username: str
) -> tuple[list[dict[str, Any]], dict[str, dict[str, int]]]:
    external: list[dict[str, Any]] = []
    own_summary: dict[str, dict[str, int]] = {}
    user_low = username.lower()
    for item in pr_items:
        repo = _extract_repo_name(item)
        owner = repo.split("/", 1)[0] if "/" in repo else ""
        merged_at = (item.get("pull_request") or {}).get("merged_at")
        status = "merged" if merged_at else str(item.get("state", "open"))
        if owner.lower() != user_low:
            external.append(item)
            continue
        bucket = own_summary.setdefault(repo, {"merged": 0, "open": 0, "closed": 0})
        bucket[status] = bucket.get(status, 0) + 1
    return external, own_summary


def _enrich_parallel(keys: list[str], fn: Callable[[str], Any]) -> dict[str, Any]:
    if not keys:
        return {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(fn, keys))
    return dict(zip(keys, results))


def _enrich_external_prs(
    external_items: list[dict[str, Any]], runner: Runner
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    repos = sorted({_extract_repo_name(p) for p in external_items if _extract_repo_name(p)})
    repo_meta = _enrich_parallel(repos, lambda r: runner(["gh", "api", f"/repos/{r}"]))

    pr_keys = [f"{_extract_repo_name(p)}#{p['number']}" for p in external_items]
    pr_details = _enrich_parallel(
        pr_keys,
        lambda k: runner(["gh", "api", f"/repos/{k.split('#')[0]}/pulls/{k.split('#')[1]}"]),
    )

    enriched = []
    for item in external_items:
        repo = _extract_repo_name(item)
        num = int(item["number"])
        detail = pr_details[f"{repo}#{num}"]
        meta = repo_meta.get(repo, {})
        enriched.append({
            "repo": repo,
            "number": num,
            "title": item.get("title", ""),
            "url": item.get("html_url", ""),
            "status": "merged" if detail.get("merged") else str(detail.get("state", "open")),
            "created_at": item.get("created_at"),
            "merged_at": detail.get("merged_at"),
            "closed_at": detail.get("closed_at"),
            "additions": detail.get("additions", 0),
            "deletions": detail.get("deletions", 0),
            "changed_files": detail.get("changed_files", 0),
            "language": meta.get("language"),
            "repo_stars": meta.get("stargazers_count", 0),
        })
    return enriched, repo_meta


def _enrich_external_issues(issue_items: list[dict[str, Any]], runner: Runner) -> list[dict[str, Any]]:
    keys = [f"{_extract_repo_name(i)}#{i['number']}" for i in issue_items]
    details = _enrich_parallel(
        keys,
        lambda k: runner(["gh", "api", f"/repos/{k.split('#')[0]}/issues/{k.split('#')[1]}"]),
    )
    out = []
    for item in issue_items:
        repo = _extract_repo_name(item)
        num = int(item["number"])
        det = details[f"{repo}#{num}"]
        out.append({
            "platform": "github",
            "repo": repo,
            "number": num,
            "title": item.get("title", ""),
            "url": item.get("html_url", ""),
            "state": det.get("state", item.get("state")),
            "state_reason": det.get("state_reason"),
            "labels": [lb.get("name", "") for lb in det.get("labels", [])],
            "created_at": item.get("created_at"),
            "closed_at": det.get("closed_at"),
        })
    return out


def _enrich_external_reviews(
    review_items: list[dict[str, Any]], username: str, runner: Runner
) -> list[dict[str, Any]]:
    keys = [f"{_extract_repo_name(i)}#{i['number']}" for i in review_items]
    pr_map = _enrich_parallel(
        keys, lambda k: runner(["gh", "api", f"/repos/{k.split('#')[0]}/pulls/{k.split('#')[1]}"])
    )
    rev_map = _enrich_parallel(
        keys,
        lambda k: runner(["gh", "api", f"/repos/{k.split('#')[0]}/pulls/{k.split('#')[1]}/reviews"]),
    )
    user_low = username.lower()
    out = []
    for item in review_items:
        repo = _extract_repo_name(item)
        num = int(item["number"])
        key = f"{repo}#{num}"
        pr = pr_map[key]
        mine = [
            rv for rv in rev_map[key]
            if ((rv.get("user") or {}).get("login") or "").lower() == user_low
        ]
        times = sorted(rv.get("submitted_at") for rv in mine if rv.get("submitted_at"))
        states = sorted({str(rv.get("state", "")) for rv in mine if rv.get("state")})
        out.append({
            "platform": "github",
            "repo": repo,
            "number": num,
            "title": item.get("title", ""),
            "url": item.get("html_url", ""),
            "pr_status": "merged" if pr.get("merged") else str(pr.get("state", "open")),
            "pr_merged_at": pr.get("merged_at"),
            "review_states": states,
            "first_reviewed_at": times[0] if times else None,
            "last_reviewed_at": times[-1] if times else None,
        })
    return out


def _enrich_own_repos(
    repos: list[dict[str, Any]], username: str, runner: Runner
) -> list[dict[str, Any]]:
    user_low = username.lower()
    active_orig = [
        r["full_name"]
        for r in repos
        if not r.get("fork")
        and not r.get("archived")
        and r.get("full_name", "").lower() != f"{user_low}/{user_low}"
    ]
    rels = _enrich_parallel(active_orig, lambda n: runner(["gh", "api", f"/repos/{n}/releases?per_page=1"]))
    tags = _enrich_parallel(active_orig, lambda n: runner(["gh", "api", f"/repos/{n}/tags?per_page=1"]))
    out = []
    for r in repos:
        name = r["full_name"]
        r_rels = rels.get(name) or []
        r_tags = tags.get(name) or []
        out.append({
            "full_name": name,
            "fork": bool(r.get("fork")),
            "archived": bool(r.get("archived")),
            "language": r.get("language"),
            "stars": r.get("stargazers_count", 0),
            "forks": r.get("forks_count", 0),
            "description": r.get("description") or "",
            "topics": r.get("topics") or [],
            "homepage": r.get("homepage") or "",
            "html_url": r.get("html_url") or f"https://github.com/{name}",
            "license": (r.get("license") or {}).get("spdx_id"),
            "created_at": r.get("created_at"),
            "pushed_at": r.get("pushed_at"),
            "latest_release": r_rels[0].get("tag_name") if r_rels else None,
            "latest_tag": r_tags[0].get("name") if r_tags else None,
        })
    return out


def _collect_historical_upstreams(
    cfg: dict[str, Any], username: str, runner: Runner, probe_runner: ProbeRunner
) -> list[dict[str, Any]]:
    out = []
    for entry in cfg.get("historical_upstreams", []):
        upstream = entry["upstream_repo"]
        fork_repo = entry["fallback_fork"]
        available, _ = probe_runner(["gh", "api", f"/repos/{upstream}"])
        commits = _paginate_github_list(f"/repos/{fork_repo}/commits?author={username}", runner)
        dates = sorted(
            (c.get("commit") or {}).get("author", {}).get("date") or ""
            for c in commits
            if (c.get("commit") or {}).get("author", {}).get("date")
        )
        samples = [
            {
                "sha": (c.get("sha") or "")[:8],
                "date": ((c.get("commit") or {}).get("author") or {}).get("date"),
                "title": ((c.get("commit") or {}).get("message") or "").splitlines()[0],
            }
            for c in (commits[:3] + (commits[-1:] if len(commits) > 3 else []))
        ]
        out.append({
            "upstream_repo": upstream,
            "upstream_available": available,
            "fallback_fork": fork_repo,
            "fallback_url": f"https://github.com/{fork_repo}",
            "language": entry.get("language"),
            "commit_count": len(commits),
            "earliest_date": dates[0] if dates else None,
            "latest_date": dates[-1] if dates else None,
            "summary": entry.get("summary", ""),
            "sample_commits": samples,
        })
    return out


def _collect_issue_resolutions(cfg: dict[str, Any], runner: Runner) -> list[dict[str, Any]]:
    out = []
    for entry in cfg.get("tracked_issue_resolutions", []):
        fix_repo = entry["fix_repo"]
        fix_commit = entry["fix_commit"]
        c_data = runner(["gh", "api", f"/repos/{fix_repo}/commits/{fix_commit}"])
        commit_obj = c_data.get("commit") or {}
        out.append({
            "issue_repo": entry["issue_repo"],
            "issue_number": int(entry["issue_number"]),
            "fix_repo": fix_repo,
            "commit_sha": (c_data.get("sha") or fix_commit)[:8],
            "commit_date": (commit_obj.get("author") or {}).get("date"),
            "commit_title": (commit_obj.get("message") or "").splitlines()[0],
            "commit_url": c_data.get("html_url") or f"https://github.com/{fix_repo}/commit/{fix_commit}",
            "cl_url": entry.get("cl_url"),
            "note": entry.get("note", ""),
        })
    return out


def collect_github(
    cfg: dict[str, Any],
    runner: Runner = run_cmd_json,
    probe_runner: ProbeRunner = run_cmd_optional_404,
) -> dict[str, Any]:
    """Collect GitHub profile, PRs, issues, reviews, repos, and historical receipts."""
    gh_cfg = cfg["github"]
    username = gh_cfg["username"]
    years = [int(y) for y in gh_cfg.get("years", [2026])]
    profile = runner(["gh", "api", f"/users/{username}"])
    gql_res = runner(["gh", "api", "graphql", "-f", f"query={_build_github_graphql_query(username, years)}"])
    gql_user = (gql_res.get("data") or {}).get("user") or {}

    raw_prs = _paginate_github_search(
        f"/search/issues?q=author:{username}+type:pr+is:public&sort=created&order=desc", runner
    )
    ext_pr_items, own_prs_summary = _split_github_prs(raw_prs, username)
    ext_prs, _ = _enrich_external_prs(ext_pr_items, runner)

    raw_issues = _paginate_github_search(
        f"/search/issues?q=author:{username}+type:issue+is:public+-user:{username}&sort=created&order=desc",
        runner,
    )
    ext_issues = _enrich_external_issues(raw_issues, runner)

    raw_reviews = _paginate_github_search(
        f"/search/issues?q=reviewed-by:{username}+type:pr+is:public+-author:{username}+-user:{username}&sort=created&order=desc",
        runner,
    )
    ext_reviews = _enrich_external_reviews(raw_reviews, username, runner)

    raw_repos = _paginate_github_list(
        "/user/repos?affiliation=owner,collaborator,organization_member&visibility=public&sort=pushed",
        runner,
    )
    own_repos = _enrich_own_repos(raw_repos, username, runner)

    return {
        "profile": {
            "login": profile.get("login"),
            "name": profile.get("name"),
            "html_url": profile.get("html_url"),
            "bio": profile.get("bio"),
            "followers": profile.get("followers", 0),
            "public_repos": profile.get("public_repos", 0),
        },
        "graphql": gql_user,
        "years": years,
        "external_prs": ext_prs,
        "own_prs_summary": own_prs_summary,
        "external_issues": ext_issues,
        "external_reviews": ext_reviews,
        "own_repos": own_repos,
        "historical_upstreams": _collect_historical_upstreams(cfg, username, runner, probe_runner),
        "issue_resolutions": _collect_issue_resolutions(cfg, runner),
    }


def _glab_cmd(host: str, *args: str) -> list[str]:
    base = ["glab", "api"]
    if host:
        base.extend(["--hostname", host])
    base.extend(args)
    return base


def _paginate_gitlab_list(host: str, path: str, runner: Runner) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for page in range(1, 51):
        sep = "&" if "?" in path else "?"
        batch = runner(_glab_cmd(host, f"{path}{sep}per_page=100&page={page}"))
        if not isinstance(batch, list):
            raise CollectionError(f"Expected list from GitLab path {path}")
        items.extend(batch)
        if len(batch) < 100:
            break
    return items


def _gitlab_graphql_query(username: str) -> str:
    return (
        f'{{ user(username: "{username}") {{ username name webUrl '
        "authoredMergeRequests(first: 100) { nodes { "
        "iid title state mergedAt createdAt webUrl "
        "project { fullPath visibility description starCount webUrl } "
        "diffStatsSummary { additions deletions fileCount } } } "
        "reviewRequestedMergeRequests(first: 100) { nodes { "
        "iid title state webUrl project { fullPath visibility } } } "
        "projectMemberships(first: 100) { nodes { "
        "accessLevel { stringValue } project { fullPath visibility description starCount webUrl } } } "
        "groupMemberships(first: 100) { nodes { "
        "accessLevel { stringValue } group { fullPath webUrl } } } } }"
    )


def _issue_project_path(issue: dict[str, Any]) -> str:
    ref = ((issue.get("references") or {}).get("full")) or ""
    if "#" in ref:
        return ref.split("#", 1)[0]
    url = issue.get("web_url") or ""
    if "/-/issues/" in url or "/-/work_items/" in url:
        marker = "/-/issues/" if "/-/issues/" in url else "/-/work_items/"
        parsed = urllib.parse.urlparse(url)
        return parsed.path.split(marker, 1)[0].lstrip("/")
    return ""


def _build_gitlab_visibility_map(
    contrib: list[dict[str, Any]], authored_mrs: list[dict[str, Any]]
) -> dict[str, str]:
    vis: dict[str, str] = {}
    for p in contrib:
        if p.get("path_with_namespace"):
            vis[p["path_with_namespace"]] = str(p.get("visibility", ""))
    for mr in authored_mrs:
        proj = mr.get("project") or {}
        if proj.get("fullPath"):
            vis[proj["fullPath"]] = str(proj.get("visibility", ""))
    return vis


def _filter_public_gitlab_issues(
    issues: list[dict[str, Any]], visibility_map: dict[str, str]
) -> list[dict[str, Any]]:
    public_issues = []
    for iss in issues:
        proj_path = _issue_project_path(iss)
        if iss.get("confidential"):
            continue
        if proj_path and visibility_map.get(proj_path, "").lower() != "public":
            continue
        public_issues.append({
            "platform": "gitlab",
            "repo": proj_path,
            "number": int(iss["iid"]),
            "title": iss.get("title", ""),
            "url": iss.get("web_url", ""),
            "state": iss.get("state"),
            "state_reason": None,
            "labels": iss.get("labels") or [],
            "created_at": iss.get("created_at"),
            "closed_at": iss.get("closed_at"),
        })
    return public_issues


def collect_gitlab(cfg: dict[str, Any], runner: Runner = run_cmd_json) -> dict[str, Any]:
    """Collect public GitLab MRs, issues, and contributed projects."""
    gl_cfg = cfg["gitlab"]
    host = gl_cfg.get("host", "gitlab.com")
    username = gl_cfg["username"]

    user = runner(_glab_cmd(host, "user"))
    if user.get("username") != username:
        raise CollectionError(
            f"GitLab authenticated user {user.get('username')!r} != configured {username!r}"
        )

    gql = runner(_glab_cmd(host, "graphql", "-f", f"query={_gitlab_graphql_query(username)}"))
    gql_user = (gql.get("data") or {}).get("user") or {}
    authored_mrs = (gql_user.get("authoredMergeRequests") or {}).get("nodes", [])
    issues = _paginate_gitlab_list(host, "issues?scope=created_by_me&state=all", runner)
    contrib = _paginate_gitlab_list(host, f"users/{username}/contributed_projects", runner)

    visibility_map = _build_gitlab_visibility_map(contrib, authored_mrs)
    public_mrs = [
        mr for mr in authored_mrs
        if ((mr.get("project") or {}).get("visibility") or "").lower() == "public"
    ]
    return {
        "profile": {
            "username": user.get("username"),
            "name": user.get("name"),
            "web_url": user.get("web_url"),
            "host": host,
        },
        "merge_requests": public_mrs,
        "issues": _filter_public_gitlab_issues(issues, visibility_map),
        "contributed_projects": [
            {
                "path": p.get("path_with_namespace"),
                "stars": p.get("star_count", 0),
                "web_url": p.get("web_url"),
                "description": p.get("description") or "",
            }
            for p in contrib
            if str(p.get("visibility", "")).lower() == "public"
        ],
    }


def collect_pypi(cfg: dict[str, Any], fetcher: Fetcher = fetch_url_json) -> list[dict[str, Any]]:
    """Collect published package metadata from PyPI JSON endpoints."""
    packages = []
    for entry in cfg.get("pypi_packages", []):
        pkg = entry["package"]
        data = fetcher(f"https://pypi.org/pypi/{pkg}/json", 15)
        info = data.get("info") or {}
        version = info.get("version") or ""
        files = (data.get("releases") or {}).get(version) or []
        release_date = files[0].get("upload_time_iso_8601") if files else None
        packages.append({
            "package": pkg,
            "repo": entry["repo"],
            "version": version,
            "summary": info.get("summary") or "",
            "url": f"https://pypi.org/project/{pkg}/",
            "requires_python": info.get("requires_python") or "",
            "release_date": release_date,
        })
    return packages


def _normalize_upstream_prs(
    cfg: dict[str, Any], gh_data: dict[str, Any], gl_data: dict[str, Any]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    mirrors = {m["github_repo"]: m for m in cfg.get("mirror_links", [])}
    merged: list[dict[str, Any]] = []
    opened: list[dict[str, Any]] = []

    for pr in gh_data.get("external_prs", []):
        mirror = mirrors.get(pr["repo"])
        item = {
            "platform": "github",
            "repo": pr["repo"],
            "number": pr["number"],
            "id_label": f"#{pr['number']}",
            "title": pr["title"],
            "url": pr["url"],
            "status": pr["status"],
            "language": pr.get("language"),
            "repo_stars": pr.get("repo_stars", 0),
            "created_at": pr.get("created_at"),
            "merged_at": pr.get("merged_at"),
            "additions": pr.get("additions", 0),
            "deletions": pr.get("deletions", 0),
            "changed_files": pr.get("changed_files", 0),
            "mirror": mirror,
        }
        (merged if pr["status"] == "merged" else opened).append(item)

    for mr in gl_data.get("merge_requests", []):
        proj = mr.get("project") or {}
        diff = mr.get("diffStatsSummary") or {}
        state = str(mr.get("state", "")).lower()
        is_merged = state == "merged" or bool(mr.get("mergedAt"))
        item = {
            "platform": "gitlab",
            "repo": proj.get("fullPath", ""),
            "number": int(mr["iid"]),
            "id_label": f"!{mr['iid']}",
            "title": mr.get("title", ""),
            "url": mr.get("webUrl", ""),
            "status": "merged" if is_merged else ("open" if state == "opened" else state),
            "language": "Go",
            "repo_stars": proj.get("starCount", 0),
            "created_at": mr.get("createdAt"),
            "merged_at": mr.get("mergedAt"),
            "additions": diff.get("additions", 0),
            "deletions": diff.get("deletions", 0),
            "changed_files": diff.get("fileCount", 0),
            "mirror": None,
        }
        if item["status"] == "merged":
            merged.append(item)
        elif item["status"] == "open":
            opened.append(item)

    merged.sort(key=lambda x: (x.get("merged_at") or "", x["repo"], -x["number"]), reverse=True)
    opened.sort(key=lambda x: (x.get("created_at") or "", x["repo"], -x["number"]), reverse=True)
    return merged, opened


def _classify_issues(
    gh_data: dict[str, Any], gl_data: dict[str, Any], merged_prs: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    resolutions = {
        (r["issue_repo"], int(r["issue_number"])): r for r in gh_data.get("issue_resolutions", [])
    }
    merged_gl_repos = {p["repo"] for p in merged_prs if p["platform"] == "gitlab"}
    all_issues = list(gh_data.get("external_issues", [])) + list(gl_data.get("issues", []))
    accepted: list[dict[str, Any]] = []
    other: list[dict[str, Any]] = []
    for iss in all_issues:
        key = (iss["repo"], int(iss["number"]))
        res = resolutions.get(key)
        is_gl_fixed = (
            iss["platform"] == "gitlab"
            and iss.get("state") == "closed"
            and iss["repo"] in merged_gl_repos
        )
        is_accepted = bool(res) or iss.get("state_reason") == "completed" or is_gl_fixed
        enriched = dict(iss)
        if res:
            enriched["resolution"] = res
        (accepted if is_accepted else other).append(enriched)
    accepted.sort(key=lambda x: (x.get("created_at") or "", x["repo"], -x["number"]), reverse=True)
    other.sort(key=lambda x: (x.get("created_at") or "", x["repo"], -x["number"]), reverse=True)
    return accepted, other


def _build_own_projects(
    cfg: dict[str, Any], gh_data: dict[str, Any], pypi_data: list[dict[str, Any]]
) -> dict[str, Any]:
    gql = gh_data.get("graphql") or {}
    pinned = [n.get("nameWithOwner") for n in (gql.get("pinnedItems") or {}).get("nodes", []) if n.get("nameWithOwner")]
    years = sorted(gh_data.get("years", [2026]))
    latest_year = years[-1] if years else 2026
    commits_map = {
        (c.get("repository") or {}).get("nameWithOwner"): (c.get("contributions") or {}).get("totalCount", 0)
        for c in ((gql.get(f"y{latest_year}") or {}).get("commitContributionsByRepository") or [])
    }
    pypi_by_repo = {p["repo"]: p for p in pypi_data}
    own_prs = gh_data.get("own_prs_summary") or {}
    user_low = cfg["github"]["username"].lower()

    active_by_name: dict[str, dict[str, Any]] = {}
    counts = {"total_public": 0, "active_original": 0, "archived_original": 0, "forks": 0, "profile_repo": 0}
    for repo in gh_data.get("own_repos", []):
        counts["total_public"] += 1
        name = repo["full_name"]
        if repo.get("fork"):
            counts["forks"] += 1
            continue
        if name.lower() == f"{user_low}/{user_low}":
            counts["profile_repo"] += 1
            continue
        if repo.get("archived"):
            counts["archived_original"] += 1
            continue
        counts["active_original"] += 1
        item = dict(repo)
        item["pinned"] = name in pinned
        item["commits_latest_year"] = commits_map.get(name, 0)
        item["own_prs_merged"] = (own_prs.get(name) or {}).get("merged", 0)
        item["pypi"] = pypi_by_repo.get(name)
        active_by_name[name] = item

    assigned: set[str] = set()
    groups = []
    for grp in cfg.get("project_groups", []):
        repos_in_grp = [active_by_name[n] for n in grp.get("repos", []) if n in active_by_name]
        assigned.update(r["full_name"] for r in repos_in_grp)
        groups.append({
            "key": grp["key"],
            "title": grp["title"],
            "note": grp.get("note", ""),
            "repos": repos_in_grp,
        })
    leftover = sorted(
        (r for n, r in active_by_name.items() if n not in assigned),
        key=lambda x: (x.get("pushed_at") or "", x["full_name"]),
        reverse=True,
    )
    if leftover:
        groups.append({"key": "other_active", "title": "Other Active Repositories", "note": "", "repos": leftover})
    return {"pinned": pinned, "groups": groups, "pypi_packages": pypi_data, "counts": counts}


def _extract_year_totals(gh_data: dict[str, Any]) -> dict[str, dict[str, int]]:
    gql = gh_data.get("graphql") or {}
    totals: dict[str, dict[str, int]] = {}
    for yr in gh_data.get("years", []):
        c = gql.get(f"y{yr}") or {}
        totals[str(yr)] = {
            "commits": c.get("totalCommitContributions", 0),
            "prs": c.get("totalPullRequestContributions", 0),
            "issues": c.get("totalIssueContributions", 0),
            "reviews": c.get("totalPullRequestReviewContributions", 0),
        }
    return totals


def build_snapshot(
    cfg: dict[str, Any],
    gh_data: dict[str, Any],
    gl_data: dict[str, Any],
    pypi_data: list[dict[str, Any]],
    collected_at: str,
) -> dict[str, Any]:
    """Merge GitHub, GitLab, and PyPI facts into a normalized snapshot."""
    merged_prs, open_prs = _normalize_upstream_prs(cfg, gh_data, gl_data)
    accepted_issues, other_issues = _classify_issues(gh_data, gl_data, merged_prs)
    reviews = sorted(
        gh_data.get("external_reviews", []),
        key=lambda x: (x.get("pr_merged_at") or x.get("last_reviewed_at") or "", x["repo"], -x["number"]),
        reverse=True,
    )
    historical = list(gh_data.get("historical_upstreams", []))
    own_projects = _build_own_projects(cfg, gh_data, pypi_data)
    return {
        "schema_version": int(cfg.get("schema_version", 1)),
        "collected_at": collected_at,
        "sources": {
            "github": gh_data.get("profile", {}),
            "github_year_totals": _extract_year_totals(gh_data),
            "gitlab": gl_data.get("profile", {}),
            "pypi_count": len(pypi_data),
        },
        "upstream": {
            "merged_prs_mrs": merged_prs,
            "open_prs_mrs": open_prs,
            "accepted_issues": accepted_issues,
            "other_issues": other_issues,
            "code_reviews": reviews,
            "historical_upstreams": historical,
        },
        "own_projects": own_projects,
        "summary": {
            "merged_upstream_prs_mrs": len(merged_prs),
            "open_upstream_prs_mrs": len(open_prs),
            "accepted_issues": len(accepted_issues),
            "code_reviews": len(reviews),
            "historical_upstream_commits": sum(h.get("commit_count", 0) for h in historical),
            "active_original_repos": own_projects["counts"]["active_original"],
            "pypi_packages": len(pypi_data),
        },
    }


def _esc_cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def _render_merged_section(merged: list[dict[str, Any]]) -> list[str]:
    lines = [
        "## Upstream Contributions — Merged PRs & MRs",
        "",
        "| Platform / Repo | ID | Lang (Stars) | Merged | Diff | Summary |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for item in merged:
        lang = item.get("language") or "-"
        stars = item.get("repo_stars", 0)
        merged_day = (item.get("merged_at") or "")[:10]
        diff = f"+{item.get('additions', 0)}/-{item.get('deletions', 0)} ({item.get('changed_files', 0)}f)"
        summary = _esc_cell(item["title"])
        if item.get("mirror"):
            summary += f" *(mirror: `{item['mirror']['gitlab_project']}`)*"
        lines.append(
            f"| {item['platform']} · [{item['repo']}](https://{item['platform']}.com/{item['repo']}) "
            f"| [{item['id_label']}]({item['url']}) | {lang} ({stars}) | {merged_day} | {diff} | {summary} |"
        )
    lines.append("")
    return lines


def _render_issues_and_reviews(accepted: list[dict[str, Any]], reviews: list[dict[str, Any]]) -> list[str]:
    lines = ["## Upstream Contributions — Accepted Issues & Code Reviews", ""]
    if accepted:
        lines.extend(["### Accepted / Resolved Issues", ""])
        for iss in accepted:
            res = iss.get("resolution")
            if res:
                extra = f" -> `{res['fix_repo']}@{res['commit_sha']}`"
                if res.get("cl_url"):
                    extra += f" ([CL]({res['cl_url']}))"
            else:
                extra = " *(resolved alongside merged upstream MR)*" if iss["platform"] == "gitlab" else ""
            lines.append(f"- [{iss['repo']}#{iss['number']}]({iss['url']}): {iss['title']}{extra}")
        lines.append("")
    if reviews:
        lines.extend(["### Substantive Code Reviews", ""])
        for rv in reviews:
            states = ", ".join(rv.get("review_states") or [])
            lines.append(
                f"- [{rv['repo']}#{rv['number']}]({rv['url']}) ({rv['pr_status']}): "
                f"{rv['title']} — review states: `{states}`"
            )
        lines.append("")
    return lines


def _render_historical_and_open(
    historical: list[dict[str, Any]], opened: list[dict[str, Any]]
) -> list[str]:
    lines = ["## Upstream Contributions — Historical (Upstream Unavailable)", ""]
    for h in historical:
        status = "available" if h.get("upstream_available") else "HTTP 404 (upstream offline)"
        d0 = (h.get("earliest_date") or "")[:10]
        d1 = (h.get("latest_date") or "")[:10]
        lines.append(
            f"- **{h['upstream_repo']}** ({h.get('language') or '-'}) — status: `{status}`; "
            f"**{h.get('commit_count', 0)} merged commits** ({d0} .. {d1}) preserved in "
            f"[{h['fallback_fork']}]({h['fallback_url']}). {h.get('summary', '')}"
        )
    lines.extend([
        "",
        "## Upstream Contributions — In Review (Open)",
        "",
        "| Repo | ID | Lang (Stars) | Opened | Diff | Title |",
        "| --- | --- | --- | --- | --- | --- |",
    ])
    for item in opened:
        lang = item.get("language") or "-"
        stars = item.get("repo_stars", 0)
        opened_day = (item.get("created_at") or "")[:10]
        diff = f"+{item.get('additions', 0)}/-{item.get('deletions', 0)}"
        lines.append(
            f"| {item['repo']} | [{item['id_label']}]({item['url']}) | {lang} ({stars}) "
            f"| {opened_day} | {diff} | {_esc_cell(item['title'])} |"
        )
    lines.append("")
    return lines


def _render_own_projects(own: dict[str, Any]) -> list[str]:
    lines = ["## Own Open-Source Projects", ""]
    for grp in own.get("groups", []):
        if not grp.get("repos"):
            continue
        lines.append(f"### {grp['title']}")
        lines.append("")
        if grp.get("note"):
            lines.append(f"> {grp['note']}")
            lines.append("")
        lines.extend([
            "| Repository | Lang | Release / PyPI | Activity | Description |",
            "| --- | --- | --- | --- | --- |",
        ])
        for r in grp["repos"]:
            ver = r.get("latest_release") or r.get("latest_tag") or "-"
            pypi = r.get("pypi")
            if pypi:
                ver = f"[PyPI {pypi['version']}]({pypi['url']})"
            act = f"{r.get('commits_latest_year', 0)} commits"
            if r.get("own_prs_merged"):
                act += f" · {r['own_prs_merged']} PRs"
            lines.append(
                f"| [{r['full_name']}]({r['html_url']}) | {r.get('language') or '-'} "
                f"| {ver} | {act} | {_esc_cell(r.get('description') or '-')} |"
            )
        lines.append("")
    return lines


def render_markdown(snapshot: dict[str, Any]) -> str:
    """Render a deterministic Markdown report from a contributions snapshot."""
    src = snapshot["sources"]
    gh_user = src["github"].get("login", "")
    gl_user = src["gitlab"].get("username", "")
    s = snapshot["summary"]
    lines = [
        "# Open-Source Contributions Inventory",
        "",
        f"- **Snapshot**: `{snapshot['collected_at']}`",
        f"- **Sources**: GitHub (`{gh_user}`) · GitLab (`{gl_user}` @ `{src['gitlab'].get('host', 'gitlab.com')}`) · PyPI (`{s['pypi_packages']}` packages)",
        "- **Refresh**: `python scripts/collect_contributions.py` · **Check**: `python scripts/collect_contributions.py --check`",
        "",
        "## Summary",
        "",
        f"- **Merged upstream PRs/MRs**: {s['merged_upstream_prs_mrs']}",
        f"- **In-review (open) upstream PRs/MRs**: {s['open_upstream_prs_mrs']}",
        f"- **Accepted / resolved upstream issues**: {s['accepted_issues']}",
        f"- **Substantive external code reviews**: {s['code_reviews']}",
        f"- **Historical upstream commits (offline repo, preserved in fork)**: {s['historical_upstream_commits']}",
        f"- **Active original repositories**: {s['active_original_repos']} ({s['pypi_packages']} published on PyPI)",
        "",
    ]
    up = snapshot["upstream"]
    lines.extend(_render_merged_section(up["merged_prs_mrs"]))
    lines.extend(_render_issues_and_reviews(up["accepted_issues"], up["code_reviews"]))
    lines.extend(_render_historical_and_open(up["historical_upstreams"], up["open_prs_mrs"]))
    lines.extend(_render_own_projects(snapshot["own_projects"]))
    return "\n".join(lines).rstrip() + "\n"


def _write_text_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for live collection, offline re-render, and staleness check."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--json-out", type=Path, default=DEFAULT_JSON_OUT)
    parser.add_argument("--md-out", type=Path, default=DEFAULT_MD_OUT)
    parser.add_argument("--render-only", action="store_true", help="render markdown from existing json-out")
    parser.add_argument("--check", action="store_true", help="fail if md-out is missing or stale relative to json-out")
    args = parser.parse_args(argv)

    try:
        if args.check:
            if not args.json_out.is_file():
                print(f"STALE: missing {args.json_out}", file=sys.stderr)
                return 1
            snapshot = json.loads(args.json_out.read_text(encoding="utf-8"))
            expected = render_markdown(snapshot)
            if not args.md_out.is_file() or args.md_out.read_text(encoding="utf-8") != expected:
                print(f"STALE: {args.md_out}", file=sys.stderr)
                return 1
            print(f"[PASS] {args.md_out} matches {args.json_out}")
            return 0

        if args.render_only:
            if not args.json_out.is_file():
                raise CollectionError(f"Missing snapshot JSON: {args.json_out}")
            snapshot = json.loads(args.json_out.read_text(encoding="utf-8"))
            _write_text_lf(args.md_out, render_markdown(snapshot))
            print(f"rendered {args.md_out} from {args.json_out}")
            return 0

        cfg = json.loads(args.config.read_text(encoding="utf-8"))
        collected_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        snapshot = build_snapshot(cfg, collect_github(cfg), collect_gitlab(cfg), collect_pypi(cfg), collected_at)
        _write_text_lf(args.json_out, json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n")
        _write_text_lf(args.md_out, render_markdown(snapshot))
        s = snapshot["summary"]
        print(
            f"wrote {args.json_out} and {args.md_out}: "
            f"{s['merged_upstream_prs_mrs']} merged, {s['open_upstream_prs_mrs']} open, "
            f"{s['accepted_issues']} accepted issues, {s['code_reviews']} reviews, "
            f"{s['active_original_repos']} active repos ({s['pypi_packages']} PyPI)"
        )
        return 0
    except (CollectionError, OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
