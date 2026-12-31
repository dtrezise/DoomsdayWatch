#!/usr/bin/env python3
"""Load and validate the Watch log: short, dated, sourced entries (site/dispatches.json)."""
import json
import re
from datetime import date, datetime
from pathlib import Path

from validate import ROOT, SECTORS

EVIDENCE = {'official': 'Official record', 'reported': 'Press report'}
REQUIRED = ('id', 'slug', 'event_date', 'logged_at', 'sector', 'label', 'headline', 'summary', 'unknown', 'evidence', 'sources')


def load(root=ROOT):
    data = json.loads((Path(root)/'site/dispatches.json').read_text())
    errors = []
    updated = datetime.fromisoformat(data['updated_at'])
    if updated.tzinfo is None:
        raise ValueError('dispatches: updated_at needs a time zone')
    seen = set()
    featured = 0
    for n, entry in enumerate(data['entries']):
        name = entry.get('id', f'entry {n}')
        missing = [k for k in REQUIRED if not entry.get(k)]
        if missing:
            errors.append(f'{name}: missing {", ".join(missing)}')
            continue
        if not re.fullmatch(r'W\d{3,}', entry['id']):
            errors.append(f'{name}: ID must look like W001')
        if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', entry['slug']):
            errors.append(f'{name}: invalid slug')
        for key in (entry['id'], entry['slug']):
            if key in seen:
                errors.append(f'{name}: duplicate {key}')
            seen.add(key)
        if entry['sector'] not in SECTORS:
            errors.append(f'{name}: invalid sector')
        if entry['evidence'] not in EVIDENCE:
            errors.append(f'{name}: evidence must be one of {sorted(EVIDENCE)}')
        try:
            event = date.fromisoformat(entry['event_date'])
            logged = datetime.fromisoformat(entry['logged_at'])
            if logged.tzinfo is None:
                errors.append(f'{name}: logged_at needs a time zone')
            elif logged > updated:
                errors.append(f'{name}: logged after updated_at')
            if event > logged.date():
                errors.append(f'{name}: event_date is in the future')
        except (ValueError, TypeError):
            errors.append(f'{name}: invalid date')
        for source in entry['sources']:
            if not all(source.get(k) for k in ('publisher', 'title', 'url', 'read_on')):
                errors.append(f'{name}: source needs publisher, title, url and read_on')
            elif not source['url'].startswith('https://'):
                errors.append(f'{name}: source must use https')
        featured += bool(entry.get('featured'))
    if featured != 1:
        errors.append(f'exactly one entry must be featured, found {featured}')
    if errors:
        raise ValueError('\n'.join(errors))
    data['entries'].sort(key=lambda e: (e['event_date'], e['id']), reverse=True)
    return data


if __name__ == '__main__':
    try:
        log = load()
    except (ValueError, KeyError) as exc:
        print(exc)
        raise SystemExit(1)
    print(f"Watch log valid: {len(log['entries'])} entries, updated {log['updated_at']}.")
