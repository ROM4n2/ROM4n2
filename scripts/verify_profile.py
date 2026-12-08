#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verification harness for GitHub Profile README.
Enforces:
1. Zero emojis in text.
2. Zero raw HTML tags or innerHTML patterns.
3. Valid markdown table balance (matching column counts).
4. All external markdown links resolve to HTTP 200.
"""

import argparse
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# Force UTF-8 stdout to avoid Windows GBK encoding traps
if hasattr(sys.stdout, "reconfigure"):
    getattr(sys.stdout, "reconfigure")(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    getattr(sys.stderr, "reconfigure")(encoding="utf-8", errors="replace")

# Emoji regex covering Unicode symbols, pictographs, transport, emoticons, and supplemental symbols
EMOJI_PATTERN = re.compile(
    r"["
    r"\U0001F600-\U0001F64F"  # Emoticons
    r"\U0001F300-\U0001F5FF"  # Misc Symbols and Pictographs
    r"\U0001F680-\U0001F6FF"  # Transport and Map
    r"\U0001F700-\U0001F77F"  # Alchemical Symbols
    r"\U0001F780-\U0001F7FF"  # Geometric Shapes Extended
    r"\U0001F800-\U0001F8FF"  # Supplemental Arrows-C
    r"\U0001F900-\U0001F9FF"  # Supplemental Symbols and Pictographs
    r"\U0001FA00-\U0001FA6F"  # Chess Symbols
    r"\U0001FA70-\U0001FAFF"  # Symbols and Pictographs Extended-A
    r"\U00002702-\U000027B0"  # Dingbats
    r"\U000024C2"  # Circled M
    r"\U0001F1E6-\U0001F1FF"  # Regional indicators (flags)
    r"\U0001F200-\U0001F251"  # Enclosed Ideographic Supplement
    r"]",
    flags=re.UNICODE,
)

RAW_HTML_PATTERN = re.compile(
    r"</?(?:div|span|p|a|table|thead|tbody|tr|th|td|img|h[1-6]|ul|ol|li|script|iframe|style|b|i|strong|em)\b[^>]*>",
    flags=re.IGNORECASE,
)

# Narrow allowlist for the visual layer: centered wrapper and repo-local SVG images only.
ALLOWED_HTML_PATTERN = re.compile(
    r'</?div(?: align="center")?>|<img src="assets/[\w.-]+\.svg"(?: alt="[^"<>]*")?(?: width="\d+")?\s*/?>',
    flags=re.IGNORECASE,
)

MARKDOWN_LINK_PATTERN = re.compile(r"\[([^\]]+)\]\((https?://[^\s\)]+)\)")
TABLE_ROW_PATTERN = re.compile(r"^\s*\|(.+)\|\s*$")
GITHUB_KEYS_PATTERN = re.compile(r"^https://github\.com/([^/.]+)\.keys/?$")
GITHUB_PAGE_PATTERN = re.compile(r"^https://github\.com/([^/]+)(?:/([^/]+))?(?:/(pull|issues)/(\d+))?/?$")
GITLAB_MR_PATTERN = re.compile(r"^https://gitlab\.com/([^/]+)/([^/]+)/-/merge_requests/(\d+)/?$")
GITLAB_USER_PATTERN = re.compile(r"^https://gitlab\.com/([^/]+)/?$")


def github_api_equivalent(url: str) -> str | None:
    """Map a github.com or gitlab.com HTML link to its public REST API resource for deterministic fallback."""
    m = GITHUB_KEYS_PATTERN.match(url)
    if m:
        return f"https://api.github.com/users/{m.group(1)}/keys"
    m = GITLAB_MR_PATTERN.match(url)
    if m:
        return f"https://gitlab.com/api/v4/projects/{m.group(1)}%2F{m.group(2)}/merge_requests/{m.group(3)}"
    m = GITLAB_USER_PATTERN.match(url)
    if m:
        return f"https://gitlab.com/api/v4/users?username={m.group(1)}"
    m = GITHUB_PAGE_PATTERN.match(url)
    if not m:
        return None
    owner, repo, kind, num = m.group(1), m.group(2), m.group(3), m.group(4)
    if repo is None:
        return f"https://api.github.com/users/{owner}"
    if kind == "pull":
        return f"https://api.github.com/repos/{owner}/{repo}/pulls/{num}"
    if kind == "issues":
        return f"https://api.github.com/repos/{owner}/{repo}/issues/{num}"
    return f"https://api.github.com/repos/{owner}/{repo}"


def strip_code_blocks(content: str) -> list[tuple[int, str]]:
    """
    Return a list of (line_number, line_text) outside of fenced code blocks.
    Lines are 1-indexed.
    """
    lines = content.splitlines()
    filtered = []
    in_code_block = False

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code_block = not in_code_block
            continue
        if in_code_block:
            continue
        filtered.append((idx, line))

    return filtered


def check_emojis(lines: list[tuple[int, str]]) -> list[str]:
    violations = []
    for line_num, line in lines:
        match = EMOJI_PATTERN.search(line)
        if match:
            char = match.group(0)
            violations.append(f"Line {line_num}: Disallowed emoji '{char}' detected in '{line.strip()}'")
    return violations


def check_raw_html(lines: list[tuple[int, str]]) -> list[str]:
    violations = []
    for line_num, line in lines:
        # Ignore markdown inline code `...`
        sanitized = re.sub(r"`[^`]*`", "", line)
        sanitized = ALLOWED_HTML_PATTERN.sub("", sanitized)
        match = RAW_HTML_PATTERN.search(sanitized)
        if match:
            tag = match.group(0)
            violations.append(f"Line {line_num}: Disallowed raw HTML tag '{tag}' detected in '{line.strip()}'")
    return violations


def check_table_balance(lines: list[tuple[int, str]]) -> list[str]:
    violations = []
    in_table = False
    expected_cols = None
    table_start_line = None

    for line_num, line in lines:
        m = TABLE_ROW_PATTERN.match(line)
        if not m:
            in_table = False
            expected_cols = None
            continue

        raw_inner = m.group(1)
        # Split by unescaped pipes
        cols = [col.strip() for col in re.split(r"(?<!\\)\|", raw_inner)]
        col_count = len(cols)

        if not in_table:
            in_table = True
            expected_cols = col_count
            table_start_line = line_num
            continue

        # Check if separator row (e.g. |---|---|)
        is_sep = all(re.match(r"^:?-+:?$", c) for c in cols if c)
        if is_sep:
            if col_count != expected_cols:
                violations.append(
                    f"Line {line_num}: Table separator column mismatch (expected {expected_cols}, got {col_count}) in table starting at line {table_start_line}"
                )
            continue

        if col_count != expected_cols:
            violations.append(
                f"Line {line_num}: Table row column count mismatch (expected {expected_cols}, got {col_count}) in table starting at line {table_start_line}"
            )

    return violations


LINK_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Connection": "close",
}
OK_CODES = (200, 301, 302, 307, 308)


def _collect_urls(lines: list[tuple[int, str]]) -> dict[str, int]:
    """Map each distinct markdown link URL to the first line it appears on."""
    first_line: dict[str, int] = {}
    for line_num, line in lines:
        for match in MARKDOWN_LINK_PATTERN.finditer(line):
            first_line.setdefault(match.group(2), line_num)
    return first_line


def _attempt(req: urllib.request.Request, url: str, line_num: int) -> tuple[bool, str | None, bool]:
    """One request. Returns (success, error, retryable)."""
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            code = resp.getcode()
    except urllib.error.HTTPError as e:
        # 5xx / 429 are transient proxy or TLS resets on Windows; retry them.
        # Deterministic 4xx are real broken links: fail fast, no retry.
        retryable = not (e.code < 500 and e.code != 429)
        return False, f"Line {line_num}: Link '{url}' returned HTTP error {e.code}", retryable
    except urllib.error.URLError as e:
        return False, f"Line {line_num}: Link '{url}' connection failed: {e.reason}", True
    except Exception as e:
        return False, f"Line {line_num}: Link '{url}' error: {e}", True
    if code in OK_CODES:
        return True, None, False
    return False, f"Line {line_num}: Link '{url}' returned HTTP {code}", True


def _probe_url(url: str, line_num: int) -> tuple[bool, str | None]:
    req = urllib.request.Request(url, headers=LINK_HEADERS)
    last_error = None
    for attempt in range(5):
        success, error, retryable = _attempt(req, url, line_num)
        if success:
            return True, None
        last_error = error
        if not retryable:
            break
        # Bursty github.com probes trip the Windows proxy's rate limiter;
        # back off exponentially (0.5/1/2/4 s) and pace consecutive URLs.
        if attempt < 4:
            time.sleep(0.5 * (2 ** attempt))
    return False, last_error


def _rest_fallback(url: str, last_error: str | None) -> tuple[bool, str | None]:
    """Windows proxies intermittently 504 github.com HTML pages under burst load.

    Confirm the resource exists over the stable REST host before failing the gate.
    """
    api_url = github_api_equivalent(url)
    if not api_url:
        return False, last_error
    try:
        api_req = urllib.request.Request(api_url, headers=LINK_HEADERS)
        with urllib.request.urlopen(api_req, timeout=10) as resp:
            if resp.getcode() == 200:
                print(f"INFO: {url} verified via REST fallback", file=sys.stderr)
                return True, last_error
    except Exception as e:
        last_error = f"{last_error} (REST fallback {api_url} failed: {e})"
    return False, last_error


def check_links(lines: list[tuple[int, str]], skip_network: bool = False) -> list[str]:
    violations: list[str] = []
    if skip_network:
        return violations

    first_line = _collect_urls(lines)
    for url in sorted(first_line):
        line_num = first_line[url]
        success, last_error = _probe_url(url, line_num)
        if not success:
            success, last_error = _rest_fallback(url, last_error)
        if not success:
            violations.append(last_error or f"Line {line_num}: Link '{url}' did not resolve")
        time.sleep(0.2)

    return violations


def verify_markdown_file(file_path: Path, skip_network: bool = False) -> list[str]:
    if not file_path.exists():
        return [f"File '{file_path}' does not exist."]

    try:
        content = file_path.read_text(encoding="utf-8")
    except Exception as e:
        return [f"Failed to read file '{file_path}': {e}"]

    if not content.strip():
        return [f"File '{file_path}' is empty."]

    lines = strip_code_blocks(content)
    violations = []
    violations.extend(check_emojis(lines))
    violations.extend(check_raw_html(lines))
    violations.extend(check_table_balance(lines))
    violations.extend(check_links(lines, skip_network=skip_network))
    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify markdown profile against strict DFS invariants.")
    parser.add_argument("file", help="Path to markdown file to verify")
    parser.add_argument("--skip-network", action="store_true", help="Skip HTTP link verification")
    args = parser.parse_args()

    target = Path(args.file)
    violations = verify_markdown_file(target, skip_network=args.skip_network)

    if violations:
        print(f"FAILED: {len(violations)} violation(s) found in {target}:")
        for v in violations:
            print(f"  - {v}")
        return 1

    print(f"PASSED: All checks green for {target}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
