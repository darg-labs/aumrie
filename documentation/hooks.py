"""MkDocs hook: serve files from the repository as pages of the docs site.

``extra.repo_pages`` in mkdocs.yml maps a site path to a file (or folder)
elsewhere in the repository, for example ``index.md: README.md``. Each one is
added to the site straight from its real location, so every page has one
source and nothing is copied or symlinked into ``documentation/docs/``.

Links in those files are written relative to where the file really lives, for
reading on GitHub. This hook resolves every relative link against the file's
real location:

- a link to a file that is also part of the site becomes a link to that page;
- any other link becomes an absolute GitHub URL (``blob/main/`` for files,
  ``tree/main/`` for folders, ``?raw=true`` for images);
- a link to a path that does not exist is left alone, so ``--strict`` still
  reports it.

It also points each page's "edit" button at the real file.
"""

from __future__ import annotations

import os
import posixpath
import re

from mkdocs.structure.files import File

_state: dict = {"root": "", "repo": "", "site": {}}

# Inline Markdown links and images, including links around images:
# [text](target "title"), ![alt](target), [![alt](image)](target).
_MD_LINK = re.compile(r"(\]\()(<[^>]+>|[^)\s]+)")
# Reference definitions: [label]: target
_MD_REF = re.compile(r"^( {0,3}\[[^\]]+\]:\s*)(\S+)", re.MULTILINE)
# Raw HTML attributes.
_HTML_ATTR = re.compile(r"\b(src|href)=\"([^\"]+)\"")
_FENCE = re.compile(r"^\s*(```|~~~)")
_IMAGE_EXT = (".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp")


def on_config(config):
    _state["root"] = os.path.dirname(os.path.dirname(os.path.abspath(config.config_file_path)))
    _state["repo"] = config.repo_url.rstrip("/")
    return config


def on_files(files, config):
    root = _state["root"]
    for src_uri, rel in (config["extra"].get("repo_pages") or {}).items():
        path = os.path.join(root, rel)
        if os.path.isdir(path):
            for dirpath, _, names in os.walk(path):
                for name in sorted(names):
                    full = os.path.join(dirpath, name)
                    uri = posixpath.join(src_uri, os.path.relpath(full, path).replace(os.sep, "/"))
                    files.append(File.generated(config, uri, abs_src_path=full))
        elif os.path.isfile(path):
            files.append(File.generated(config, src_uri, abs_src_path=path))
        else:
            raise FileNotFoundError(f"extra.repo_pages: {rel} does not exist")
    _state["site"] = {os.path.realpath(f.abs_src_path): f.src_uri for f in files if f.abs_src_path}
    return files


def _rewrite(target: str, real_dir: str, src_uri: str, image: bool) -> str:
    bare = target[1:-1] if target.startswith("<") else target
    if not bare or bare.startswith(("#", "/")) or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", bare):
        return target
    path, sep, frag = bare.partition("#")
    resolved = os.path.normpath(os.path.join(real_dir, path))
    root = _state["root"]
    if not os.path.exists(resolved) or os.path.commonpath([root, resolved]) != root:
        return target
    site = _state["site"]
    real = os.path.realpath(resolved)
    if os.path.isdir(real) and os.path.join(real, "README.md") in site:
        real = os.path.join(real, "README.md")
    if real in site:
        rel = posixpath.relpath(site[real], posixpath.dirname(src_uri) or ".")
        return rel + sep + frag
    rel_repo = os.path.relpath(resolved, root).replace(os.sep, "/")
    if os.path.isdir(resolved):
        return f"{_state['repo']}/tree/main/{rel_repo}" + sep + frag
    if image or rel_repo.lower().endswith(_IMAGE_EXT):
        return f"{_state['repo']}/blob/main/{rel_repo}?raw=true"
    return f"{_state['repo']}/blob/main/{rel_repo}" + sep + frag


def on_page_markdown(markdown, page, config, files):
    real_path = os.path.realpath(page.file.abs_src_path)
    real_dir = os.path.dirname(real_path)
    src_uri = page.file.src_uri
    rel_repo = os.path.relpath(real_path, _state["root"]).replace(os.sep, "/")
    page.edit_url = f"{_state['repo']}/edit/main/{rel_repo}"

    def md_link(m):
        return m.group(1) + _rewrite(m.group(2), real_dir, src_uri, False)

    def md_ref(m):
        return m.group(1) + _rewrite(m.group(2), real_dir, src_uri, False)

    def html_attr(m):
        return f'{m.group(1)}="{_rewrite(m.group(2), real_dir, src_uri, m.group(1) == "src")}"'

    out, in_fence = [], False
    for line in markdown.split("\n"):
        if _FENCE.match(line):
            in_fence = not in_fence
        elif not in_fence:
            line = _MD_LINK.sub(md_link, line)
            line = _MD_REF.sub(md_ref, line)
            line = _HTML_ATTR.sub(html_attr, line)
        out.append(line)
    return "\n".join(out)
