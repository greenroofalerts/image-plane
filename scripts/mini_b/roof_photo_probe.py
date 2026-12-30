"""Single, operator-selected Photos UUID. Run on Mini A with this file and
export_icloud_photos.py also installed in ~/image-plane/scripts/mini_b on Mini B.
No global cursor, catalogue writes, or full-library transfer.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
from uuid import UUID
import export_icloud_photos as intake


def uuid_key(raw):
    return str(UUID(raw)).upper()


def source(item, database, base, exporter=intake.applescript_export):
    """Export only a named eligible item in an isolated local folder."""
    item = uuid_key(item)
    private = base / intake.safe_item_id(item)
    if intake.eligible_items(database, one=item) != [item]:
        raise RuntimeError("Requested item unavailable or ineligible")
    stats = intake.export_items(database, private, one=item, exporter=exporter)
    if stats["failed"] or stats["checked"] + stats["skipped"] != 1:
        raise RuntimeError("Local Photos export failed")
    checked(private, item)
    return private


def checked(root, item):
    records = intake.latest_records(root / "manifest.jsonl")
    if set(records) != {item}:
        raise RuntimeError("Unexpected receipt scope")
    row = records[item]
    key = intake.safe_item_id(item)
    if row["state"] != "checked" or row["safe_id"] != key:
        raise RuntimeError("Incomplete receipt")
    folder = root / "assets" / key
    if any(p.is_symlink() for p in root.rglob("*")):
        raise RuntimeError("Link in transfer")
    if not any(m["role"] == "photo" for m in row["members"]):
        raise RuntimeError("Missing still image")
    if not intake.validate_members(folder, row["members"])[0]:
        raise RuntimeError("Transfer integrity failure")
    return row


def receive(item, staged, destination, excluded, pictures):
    item = uuid_key(item)
    row = checked(staged, item)
    if not excluded.is_file() or not pictures.is_file():
        raise RuntimeError("Both local exclusion sources are required")
    if not intake.excluded_hashes(excluded) or not any(intake.excluded_pictures(pictures).values()):
        raise RuntimeError("Empty exclusion index")
    target = destination / intake.safe_item_id(item)
    with intake.directory_lock(target / ".lock"):
        results = []
        for _ in range(2):
            stats = intake.mirror_receipt(staged, target, exclusion_file=excluded,
                expected_item_ids={item}, picture_hash_file=pictures)
            folder = target / "accepted" / row["safe_id"]
            if stats["unresolved"] or stats["suppressed"] or not intake.has_identity(folder,item,row):
                raise RuntimeError("Held or missing identity")
            if not intake.validate_members(folder,row["members"],ignore={"identity.json"})[0]:
                raise RuntimeError("Destination mismatch")
            results.append(stats)
        if results[-1]["skipped"] != 1 or len(list((target/'accepted').iterdir())) != 1:
            raise RuntimeError("Replay failed")
        return {"checked_items":1,"members":len(row["members"]),"verified_replay":1,
                "newly_accepted":results[0]["accepted"],"scope":"isolated transfer only"}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role",choices=["export","probe"])
    parser.add_argument("approved_photo_uuid",type=uuid_key)
    args=parser.parse_args()
    item=args.approved_photo_uuid
    key=intake.safe_item_id(item)
    os.umask(0o077)
    if args.role=="export":
        source(item,intake.DEFAULT_DB,Path.home()/"icloud-roof-probe")
        return
    host="macminib@macminibs-mac-mini"
    root=Path.home()/"image-plane"
    output=root/"incoming"/"roof-probe"
    output.mkdir(parents=True,exist_ok=True)
    grind=root/"grind"
    excluded=grind/"excluded_moves_20260728.jsonl"
    pictures=grind/"excluded_picture_hashes_20260801.jsonl"
    if not excluded.is_file() or not pictures.is_file():
        raise RuntimeError("Missing exclusion sources")
    # Only canonical UUID characters reach the fixed remote command.
    subprocess.run(["ssh","-o","BatchMode=yes",host,
        "/usr/bin/python3 ~/image-plane/scripts/mini_b/roof_photo_probe.py export "+item],
        timeout=180,check=True)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        staged=Path(tmp)
        (staged/"assets"/key).mkdir(parents=True)
        for name in ("manifest.jsonl","assets/"+key+"/"):
            subprocess.run(["rsync","-rt","-e","ssh -o BatchMode=yes",
                host+":icloud-roof-probe/"+key+"/"+name,str(staged/name)],
                timeout=180,check=True)
        print(json.dumps(receive(item,staged,output,excluded,pictures),sort_keys=True))
        print("Counted by: one eligible Photos ID, verified members, saved identity and replay")


if __name__=="__main__":
    main()
