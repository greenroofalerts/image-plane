"""Offline scoring of independently graded roof cases. No model or network."""
import argparse
import hashlib
import json
from pathlib import Path

STAGES = ("photo_type", "observations", "advice", "advice_given_facts",
          "report_given_decision", "uncertainty")
RISKS = ("serious_miss", "unsupported_claim")


def require(value, message):
    if not value:
        raise ValueError(message)


def identifier(value):
    return isinstance(value, str) and value == value.strip() and value.lower() not in (
        "", "unknown", "none", "n/a", "unresolved", "null", "?")


def freeze(manifest):
    """Check the supplied inventory. Identity resolution happens upstream."""
    groups = {}
    cases = set()
    splits = set()
    for case in manifest:
        split = case["split"]
        require(split in ("teach", "dev", "sealed"), "invalid split")
        splits.add(split)
        cid = case["case_id"]
        require(identifier(cid) and cid not in cases, "missing or repeated case")
        cases.add(cid)
        for field in ("site_id", "photo_hashes", "sequence_ids"):
            values = [case[field]] if field == "site_id" else case[field]
            require(isinstance(values, list) and values, "missing " + field)
            for value in values:
                require(identifier(value), "unresolved " + field)
                key = (field, value.casefold())
                require(groups.setdefault(key, split) == split, "split overlap in " + field)
        require(identifier(case["reference_version"]), "missing reference version")
    require(splits == {"teach", "dev", "sealed"}, "need all three splits")
    data = json.dumps(sorted(manifest, key=lambda c: c["case_id"]),
                      sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def score(manifest, run):
    digest = freeze(manifest)
    require(run["manifest_sha256"] == digest, "reference inventory changed")
    split = run["split"]
    require(split in ("dev", "sealed"), "cannot assess teaching cases")
    for key in ("run_id", "model_version", "prompt_version", "grader_version"):
        require(identifier(run[key]), "missing " + key)
    expected = {c["case_id"] for c in manifest if c["split"] == split}
    sums = {k: [0, 0] for k in STAGES + RISKS}
    for row in run["grades"]:
        cid = row["case_id"]
        require(cid in expected, "duplicate or unexpected grade")
        expected.remove(cid)
        for key, counts in sums.items():
            flag = row[key]
            require(type(flag) is bool, "need a boolean grade for " + key)
            if key == "serious_miss":
                require(type(row["serious_present"]) is bool, "missing severity")
                if not row["serious_present"]:
                    require(not flag, "miss without a serious defect")
                    continue
            counts[0] += int(flag)
            counts[1] += 1
    require(not expected, "missing grades")
    return {"manifest_sha256": digest, "split": split, "run_id": run["run_id"],
            "model_version": run["model_version"], "prompt_version": run["prompt_version"],
            "grader_version": run["grader_version"], "cases": len(run["grades"]),
            "metrics": {k: dict(count=a, denominator=b, percent=round(100*a/b, 2) if b else None)
                        for k, (a, b) in sums.items()}}



# Vocabulary snapshot only, from public.id_ladder_lanes() on 2026-12-29.
# Require a reviewed schema update if the provider changes its lane names.
LANE_NAMES = frozenset(["lane0_settled_answer","lane1_job_ref","lane2_gra_sites","lane3_project_folders","lane4_xero","lane5_mail","lane6_downloads","lane7_photo_register","lane8_address_tokens"])


# Validate receipts from the shared services. Never infer a site or a duty here.
def check_identity(row, event):
    identity = row['identity']
    require(identity['decision']=='confirmed' and identity['site']==row['site_id']
            and identity['confidence'] in ('high','medium','lee_confirmed')
            and identifier(identity['receipt']), 'hold identity')
    require(identity.get('source') == 'image_plane'
            and identity.get('billable_event') == event
            and all(identifier(identity.get(k)) for k in
                    ('allocation', 'same_site_review', 'ladder_trace')),
            'need local Image Plane allocation, event, same-site review and ladder trace')
    lanes = identity['lanes']
    require(isinstance(lanes,list) and all(map(identifier,lanes)), 'missing lanes')
    require(set(lanes) <= LANE_NAMES, 'unknown lane')
    if identity['authority']=='settled':
        require('lane0_settled_answer' in lanes and identifier(identity.get('ruling')),
                'missing settled ruling')
    else:
        require(identity['authority']=='clear' and 'lane0_settled_answer' not in lanes,
                'identity conflict')
        require(len(set(x.casefold() for x in lanes))>=2,'insufficient corroboration')


def check_duty(row, event):
    d = row['duty']
    require(identifier(d['receipt']) and d['event']==event and d['coverage']=='complete',
            'hold duty')
    for field in ('open','superseded'):
        values=d[field]
        require(isinstance(values,list) and all(map(identifier,values))
                and len(set(values))==len(values),'invalid duty list')
    require(set(d['open']).isdisjoint(d['superseded']), 'conflicting duty')


def freeze_lesson(packet):
    inventory = packet['inventory']
    inventory_digest = freeze(inventory)
    rows = {r['case_id']: r for r in inventory}
    lesson = packet['lesson']
    require(lesson['status']=='approved' and identifier(lesson['approval']), 'need approval')
    require(all(identifier(lesson[k]) for k in ('id','draft','final','principle')), 'missing lesson')
    for k in ('before_photos','after_photos'):
        require(isinstance(lesson[k],list) and all(map(identifier,lesson[k])), 'photo history')
    require(lesson['draft'] != lesson['final'] or lesson['before_photos'] != lesson['after_photos'],
            'no correction')
    require(lesson['source'] in rows and rows[lesson['source']]['split']=='teach','teaching source')
    cases = packet['cases']
    require(len(cases)==2 and {c['role'] for c in cases}=={'transfer','counterexample'},
            'need transfer and counterexample')
    ids = {c['case_id'] for c in cases}
    require(len(ids)==2 and ids=={i for i,r in rows.items() if r['split']=='dev'},
            'expected complete development pair')
    require(len({rows[c]['site_id'].casefold() for c in ids}) == 2,
            'need distinct development sites')
    events = set()
    for cid in sorted(ids | {lesson['source']}):
        row = rows[cid]
        event = row['event']
        require(identifier(event) and event not in events,'missing or repeated event')
        events.add(event)
        check_identity(row, event)
        check_duty(row, event)
    frozen=[]
    for case in sorted(cases,key=lambda c:c['case_id']):
        key=case['key']
        require(set(key)==set(LESSON_FIELDS) and all(identifier(key[k]) or key[k]=='unknown' for k in LESSON_FIELDS if k!='open'),
                'incomplete reference')
        require(key['open']==rows[case['case_id']]['duty']['open'], 'reference loses duty')
        ev=case['evidence']
        require(isinstance(ev,list) and ev and all(map(identifier,ev)), 'missing visit evidence')
        frozen.append({k:case[k] for k in ('case_id','role','key','evidence')})
    raw=json.dumps([inventory_digest,lesson,frozen],sort_keys=True,separators=(',',':'))
    return hashlib.sha256(raw.encode()).hexdigest()


LESSON_FIELDS=('photo_type','observation','diagnosis','intervention','commercial_scope',
               'uncertainty','installation','open','outcome')


def replay(packet,digest):
    require(freeze_lesson(packet)==digest,'frozen evidence or key changed')
    result={'digest':digest}
    for phase in ('before','after'):
        errors={}
        for case in packet['cases']:
            record=case[phase]
            require(record['lessons']==([] if phase=='before' else [packet['lesson']['id']]),
                    'wrong lesson exposure')
            answer=record['answer']
            require(set(answer)==set(LESSON_FIELDS),'incomplete answer')
            for field in LESSON_FIELDS:
                if field=='open':
                    duties=answer[field]
                    require(isinstance(duties,list) and all(map(identifier,duties))
                            and len(duties)==len(set(duties)), 'bad answer duties')
                else:
                    require(identifier(answer[field]) or answer[field]=='unknown','invalid answer')
            errors[case['case_id']]=sorted(k for k in LESSON_FIELDS
                if (set(answer[k])!=set(case['key'][k]) if k=='open' else answer[k]!=case['key'][k]))
        result[phase+'_errors']=errors
    target=next(c['case_id'] for c in packet['cases'] if c['role']=='transfer')
    result['bounded_improvement']=bool(result['before_errors'][target]) and not any(result['after_errors'].values())
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("run", type=Path, nargs="?")
    args = parser.parse_args()
    inventory = json.loads(args.inventory.read_text())
    print(json.dumps(score(inventory, json.loads(args.run.read_text()))
                     if args.run else freeze(inventory), indent=2))
