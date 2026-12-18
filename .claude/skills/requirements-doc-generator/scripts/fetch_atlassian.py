#!/usr/bin/env python3
"""Fetch JIRA issues and Confluence pages as a Markdown source bundle.

Fallback for when no Atlassian MCP server is connected. Standard library only.

Credentials (environment variables only, never arguments):
    ATLASSIAN_BASE_URL                     e.g. https://yourcompany.atlassian.net
    ATLASSIAN_EMAIL + ATLASSIAN_API_TOKEN  Atlassian Cloud (basic auth)
    ATLASSIAN_PAT                          Server / Data Center (bearer token)

Usage:
    python fetch_atlassian.py jira PAY-142 [--children] [--out FILE]
    python fetch_atlassian.py jql "parent = PAY-100" [--max 100] [--out FILE]
    python fetch_atlassian.py confluence <page-id-or-url> [--out FILE]

Exit codes: 0 ok, 1 request/HTTP error, 2 missing configuration.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

class ConfigError(Exception):
    pass


class Client:
    def __init__(self) -> None:
        base = os.environ.get("ATLASSIAN_BASE_URL", "").rstrip("/")
        email = os.environ.get("ATLASSIAN_EMAIL")
        token = os.environ.get("ATLASSIAN_API_TOKEN")
        pat = os.environ.get("ATLASSIAN_PAT")
        missing = []
        if not base:
            missing.append("ATLASSIAN_BASE_URL")
        if not pat and not (email and token):
            missing.append("ATLASSIAN_EMAIL + ATLASSIAN_API_TOKEN (Cloud) or ATLASSIAN_PAT (Server/DC)")
        if missing:
            raise ConfigError("Missing environment variables: " + "; ".join(missing))
        self.base = base
        self.cloud = pat is None
        if self.cloud:
            raw = f"{email}:{token}".encode()
            self.auth = "Basic " + base64.b64encode(raw).decode()
        else:
            self.auth = f"Bearer {pat}"
        self.jira_api = "/rest/api/3" if self.cloud else "/rest/api/2"

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        url = self.base + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"Authorization": self.auth, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))


class _HTMLToText(HTMLParser):
    BLOCK = {"p", "div", "br", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "table", "pre"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag: str, attrs: Any) -> None:
        if tag in {"script", "style"}:
            self.skip += 1
        elif tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self.parts.append("\n\n" + "#" * (int(tag[1]) + 2) + " ")
        elif tag == "li":
            self.parts.append("\n- ")
        elif tag in {"td", "th"}:
            self.parts.append(" | ")
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"}:
            self.skip = max(0, self.skip - 1)
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.parts.append(data)


def html_to_text(html: str | None) -> str:
    if not html:
        return ""
    parser = _HTMLToText()
    parser.feed(html)
    text = "".join(parser.parts)
    text = re.sub(r"[ \t]+\n", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _name(value: Any) -> str:
    if isinstance(value, dict):
        return str(value.get("name") or value.get("value") or value.get("key") or "")
    return str(value or "")


def _text(client: Client, rendered: Any, raw: Any) -> str:
    """Prefer rendered HTML (Cloud ADF -> HTML); fall back to raw wiki text (Server/DC)."""
    if isinstance(rendered, str) and rendered:
        return html_to_text(rendered)
    return raw if isinstance(raw, str) else ""


def issue_to_md(client: Client, issue: dict[str, Any]) -> str:
    f = issue.get("fields", {})
    r = issue.get("renderedFields") or {}
    key = issue.get("key", "?")
    lines = [
        f"## {key}: {f.get('summary', '')}",
        "",
        f"- **Type:** {_name(f.get('issuetype'))}",
        f"- **Status:** {_name(f.get('status'))}",
        f"- **Priority:** {_name(f.get('priority'))}",
        f"- **Labels:** {', '.join(f.get('labels') or []) or '-'}",
        f"- **Components:** {', '.join(_name(c) for c in f.get('components') or []) or '-'}",
        f"- **Fix versions:** {', '.join(_name(v) for v in f.get('fixVersions') or []) or '-'}",
        f"- **Parent:** {(f.get('parent') or {}).get('key', '-')}",
        f"- **URL:** {client.base}/browse/{key}",
        "",
        "### Description",
        "",
        _text(client, r.get("description"), f.get("description")) or "_(empty)_",
    ]
    subtasks = f.get("subtasks") or []
    if subtasks:
        lines += ["", "### Sub-tasks", ""]
        lines += [f"- {s.get('key')}: {s.get('fields', {}).get('summary', '')}" for s in subtasks]
    links = f.get("issuelinks") or []
    if links:
        lines += ["", "### Linked issues", ""]
        for link in links:
            kind = link.get("type", {})
            if "outwardIssue" in link:
                other, rel = link["outwardIssue"], kind.get("outward", "relates to")
            else:
                other, rel = link.get("inwardIssue", {}), kind.get("inward", "relates to")
            lines.append(f"- {rel} {other.get('key')}: {other.get('fields', {}).get('summary', '')}")
    raw_comments = (f.get("comment") or {}).get("comments") or []
    rendered_comments = ((r.get("comment") or {}).get("comments")) or []
    if raw_comments:
        lines += ["", "### Comments", ""]
        for i, c in enumerate(raw_comments):
            rc = rendered_comments[i] if i < len(rendered_comments) else {}
            author = (c.get("author") or {}).get("displayName", "unknown")
            body = _text(client, rc.get("body"), c.get("body"))
            lines.append(f"- **{author}** ({c.get('created', '')[:10]}): {body}")
    # Custom fields whose rendered value looks like acceptance criteria
    for fid, val in r.items():
        if fid.startswith("customfield_") and isinstance(val, str) and re.search(r"accept|given", val, re.I):
            lines += ["", f"### Possible acceptance criteria ({fid})", "", html_to_text(val)]
    return "\n".join(lines) + "\n"


def fetch_issue(client: Client, key: str) -> dict[str, Any]:
    # "*all" so acceptance-criteria custom fields come back too.
    return client.get(f"{client.jira_api}/issue/{urllib.parse.quote(key)}",
                      {"fields": "*all", "expand": "renderedFields"})


def search(client: Client, jql: str, limit: int) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    if client.cloud:
        token = None
        while len(issues) < limit:
            params = {"jql": jql, "fields": "*all", "expand": "renderedFields",
                      "maxResults": min(50, limit - len(issues))}
            if token:
                params["nextPageToken"] = token
            data = client.get("/rest/api/3/search/jql", params)
            issues += data.get("issues", [])
            token = data.get("nextPageToken")
            if not token or data.get("isLast"):
                break
    else:
        start = 0
        while len(issues) < limit:
            data = client.get("/rest/api/2/search", {"jql": jql, "fields": "*all", "expand": "renderedFields",
                                                      "startAt": start, "maxResults": min(50, limit - len(issues))})
            batch = data.get("issues", [])
            issues += batch
            start += len(batch)
            if not batch or start >= data.get("total", 0):
                break
    return issues[:limit]


def page_id_from(ref: str) -> str:
    if ref.isdigit():
        return ref
    m = re.search(r"/pages/(\d+)", ref) or re.search(r"pageId=(\d+)", ref)
    if not m:
        raise ValueError(f"Cannot find a page ID in {ref!r}; pass the numeric page ID.")
    return m.group(1)


def fetch_page(client: Client, ref: str) -> str:
    pid = page_id_from(ref)
    if client.cloud:
        data = client.get(f"/wiki/api/v2/pages/{pid}", {"body-format": "storage"})
        body = ((data.get("body") or {}).get("storage") or {}).get("value", "")
        meta = f"- **Space ID:** {data.get('spaceId', '-')}\n- **Version:** {(data.get('version') or {}).get('number', '-')}" \
               f"\n- **Updated:** {(data.get('version') or {}).get('createdAt', '-')}"
        url = client.base + "/wiki" + ((data.get("_links") or {}).get("webui") or f"/pages/{pid}")
    else:
        data = client.get(f"/rest/api/content/{pid}", {"expand": "body.storage,space,version"})
        body = data.get("body", {}).get("storage", {}).get("value", "")
        meta = f"- **Space:** {(data.get('space') or {}).get('key', '-')}\n- **Version:** {(data.get('version') or {}).get('number', '-')}" \
               f"\n- **Updated:** {(data.get('version') or {}).get('when', '-')}"
        url = client.base + ((data.get("_links") or {}).get("webui") or f"/pages/viewpage.action?pageId={pid}")
    return f"## Confluence: {data.get('title', pid)}\n\n- **Page ID:** {pid}\n{meta}\n- **URL:** {url}\n\n{html_to_text(body)}\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind", choices=["jira", "jql", "confluence"])
    p.add_argument("ref", help="Issue key, JQL query, or Confluence page ID/URL")
    p.add_argument("--children", action="store_true", help="jira: also fetch child issues (parent = KEY)")
    p.add_argument("--max", type=int, default=100, help="jql/children: maximum issues (default 100)")
    p.add_argument("--out", help="Write Markdown here instead of stdout")
    args = p.parse_args(argv)

    try:
        client = Client()
        if args.kind == "jira":
            parts = [issue_to_md(client, fetch_issue(client, args.ref))]
            if args.children:
                kids = search(client, f"parent = {args.ref} ORDER BY rank", args.max)
                parts += [issue_to_md(client, i) for i in kids]
            md = f"# JIRA source: {args.ref}\n\n" + "\n".join(parts)
        elif args.kind == "jql":
            issues = search(client, args.ref, args.max)
            md = f"# JIRA source: `{args.ref}` ({len(issues)} issues)\n\n" + "\n".join(issue_to_md(client, i) for i in issues)
        else:
            md = "# Confluence source\n\n" + fetch_page(client, args.ref)
    except ConfigError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        return 2
    except urllib.error.HTTPError as e:
        hint = " Check the token and your permission on this project/space." if e.code in (401, 403) else ""
        print(f"HTTP {e.code} for {e.url}.{hint}", file=sys.stderr)
        return 1
    except (urllib.error.URLError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(md, encoding="utf-8")
        print(f"Wrote {out}")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
