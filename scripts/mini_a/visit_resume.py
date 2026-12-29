"""Read-only checkpoint for one historical Image Plane correction. Never runs a model."""
import argparse
import json
from pathlib import Path
from roof_eval import freeze_lesson, replay, check_identity, check_duty, identifier

FIRST = ('Recover one dated visit on Mini A. Check settled rulings and actual shared '
         'Identity Ladder trace against allocation, billable_events and sister_refs. '
         'Hold ambiguity. Missing GRA links cannot settle physical identity.')
DUTY = ('Recover the same visit duty receipt with all ten checks. Keep an undelivered '
        'report open even if the visit was paid.')
EDIT = ('Trace the approved draft, final and ordered photo choices to that visit. '
        'Separate professional judgement from style.')


def resume(packet=None, digest=None):
    if packet is None:
        return 'HOLD', FIRST
    if not isinstance(packet, dict):
        return 'HOLD', 'Invalid packet'
    rows = packet.get('inventory') or []
    teaching = [r for r in rows if isinstance(r, dict) and r.get('split') == 'teach']
    if not teaching:
        return 'HOLD', FIRST
    source = (packet.get('lesson') or {}).get('source')
    if source is None and len(teaching) == 1:
        source = teaching[0].get('case_id')
    row = next((r for r in teaching if r.get('case_id') == source), {})
    try:
        if not identifier(row.get('event')) or not identifier(row.get('site_id')):
            return 'HOLD', FIRST
        check_identity(row, row['event'])
    except (KeyError, TypeError, ValueError):
        return 'HOLD', FIRST
    try:
        check_duty(row, row['event'])
    except (KeyError, TypeError, ValueError):
        return 'HOLD', DUTY
    if not packet.get('lesson'):
        return 'HOLD', EDIT
    try:
        expected = freeze_lesson(packet)
        if digest is None:
            if any(k in c for c in packet['cases'] for k in ('before','after')):
                return 'HOLD', 'Recover the independent pre-answer digest. Never reconstruct it from answers.'
            return 'FREEZE', 'Retain this reference digest independently before comparison. ' + expected
        if digest != expected:
            return 'HOLD', 'Frozen evidence changed. Recover original references.'
        if not all(k in c for c in packet['cases'] for k in ('before','after')):
            return 'HOLD', 'Recover existing blind before and after grades for both cases.'
        result = replay(packet, digest)
    except (KeyError, TypeError):
        return 'HOLD', 'Incomplete packet. Check inventory, lesson and paired cases.'
    except ValueError as error:
        return 'HOLD', str(error)
    if not result['bounded_improvement']:
        return 'REVIEW', 'No bounded gain. Inspect saved replay errors before proceeding.'
    return 'REVIEW', ('Paired gain only. Independently check original receipts, next eligible use, '
                      'return visit with prior history only and fresh-session behaviour. No release.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet', nargs='?', type=Path)
    parser.add_argument('--digest')
    args = parser.parse_args()
    try:
        state, action = resume(json.loads(args.packet.read_text()) if args.packet else None, args.digest)
    except (OSError, ValueError, TypeError, AttributeError):
        state, action = 'HOLD', 'Unreadable or invalid packet. Check local evidence.'
    print(state, action)
    raise SystemExit(2 if state == 'HOLD' else 0)
