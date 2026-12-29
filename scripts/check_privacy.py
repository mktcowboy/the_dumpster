#!/usr/bin/env python3
"""Check repository content without printing matched private values."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys

# Distinctive fingerprints blocked unconditionally; never store private values here.
BLOCKED = {
    '8802b69f05738c4ed94b86a0fa4cee921db823e62d47a70d9034a1abcaa3bb9b',
    '614e8e1f4c3876db53f8d40288168711fa77930b5ccbf0b9626c9b01aa42d5f2',
    'e016ef65bf37def457ab09faa9d48effdf0186a7dab671318b6d39de1a4f551c',
}
# Common-name fingerprints blocked in identifying contexts (metadata, filenames,
# emails, home paths, and personal attribution) rather than bare prose/citations.
CONTEXT_BLOCKED = {
    '9fbb8412cdc93b8c5919da05fe115ab04af1b15acc0e14c91d025b249a88f268',
}
ALL_BLOCKED = BLOCKED | CONTEXT_BLOCKED

HOME_PATH_RE = re.compile(
    r'(?:^|[\s\"\x27=])(?:/(?:users|home)/[^/\s]+/|[a-z]:[/\\]users[/\\][^/\\\s]+[/\\])'
)
EMAIL_RE = re.compile(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}')
ATTRIBUTION_RE = re.compile(
    r'\b(?:prepared|compiled|curated|built|created|written)\s+for\s+([a-z0-9]+)\b'
    r'|\brepo(?:sitory)?\s+owner\s*[:=]\s*([a-z0-9]+)\b'
)
TOKEN_RE = re.compile(r'[a-z0-9]+')


def git(*args):
    return subprocess.check_output(['git', *args])


def has_head():
    return subprocess.run(
        ['git', 'rev-parse', '--verify', 'HEAD'],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ).returncode == 0


def token_hashes(text):
    return {hashlib.sha256(t.encode()).hexdigest() for t in set(TOKEN_RE.findall(text))}


def private(data, *, strict=False):
    token_set = ALL_BLOCKED if strict else BLOCKED
    for encoding in ('utf-8', 'utf-16-le', 'utf-16-be'):
        text = data.decode(encoding, errors='ignore').lower()
        if token_hashes(text) & token_set:
            return True
        if HOME_PATH_RE.search(text):
            return True
        if not strict and CONTEXT_BLOCKED:
            for match in EMAIL_RE.finditer(text):
                if token_hashes(match.group(0)) & CONTEXT_BLOCKED:
                    return True
            for match in ATTRIBUTION_RE.finditer(text):
                tok = match.group(1) or match.group(2)
                if tok and hashlib.sha256(tok.encode()).hexdigest() in CONTEXT_BLOCKED:
                    return True
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--staged', action='store_true')
    parser.add_argument('--commit')
    parser.add_argument('--history', action='store_true')
    parser.add_argument('--message')
    args = parser.parse_args()
    failed = []
    if args.message:
        if private(Path(args.message).read_bytes(), strict=True):
            failed.append('commit message')
    elif args.commit:
        if private(git('show', '-s', '--format=%an <%ae>%n%cn <%ce>%n%B', args.commit), strict=True):
            failed.append('commit metadata')
        names = git('diff-tree', '--no-commit-id', '--name-only', '-r', '--root', '--diff-filter=ACMR', '-z', args.commit)
        for name in set(names.split(b'\0')) - {b''}:
            path = name.decode()
            data = git('show', f'{args.commit}:{path}')
            if private(name, strict=True) or private(data):
                failed.append('committed file (path withheld)')
    else:
        if args.staged:
            names = (
                git('diff', '--cached', '--name-only', '--diff-filter=ACMR', '-z')
                if has_head()
                else git('ls-files', '-z')
            )
        else:
            names = git('ls-files', '-z', '--cached', '--others', '--exclude-standard')
        for name in set(names.split(b'\0')) - {b''}:
            path = name.decode()
            if args.staged:
                data = git('show', ':' + path)
            else:
                p = Path(path)
                if not p.is_file():
                    continue
                data = p.read_bytes()
            if private(name, strict=True) or private(data):
                failed.append('repository file (path withheld)')
    if args.staged or args.message:
        for field in ('GIT_AUTHOR_IDENT', 'GIT_COMMITTER_IDENT'):
            if private(git('var', field), strict=True):
                failed.append('commit identity')
    if args.history:
        if private(git('log', '--all', '--format=%an <%ae>%n%cn <%ce>%n%B'), strict=True):
            failed.append('commit history metadata')
        objects = git('rev-list', '--objects', '--all').splitlines()
        for entry in objects:
            oid, _, name = entry.partition(b' ')
            if private(name, strict=True):
                failed.append('historical filename')
            if git('cat-file', '-t', oid.decode()).strip() == b'blob':
                if private(git('cat-file', 'blob', oid.decode())):
                    failed.append('historical file content')
    if failed:
        print('Privacy check failed: ' + ', '.join(sorted(set(failed))), file=sys.stderr)
        return 1
    print('Privacy check passed.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
