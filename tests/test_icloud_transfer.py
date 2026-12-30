"""Exercise the real shell runner with local transport and synthetic Photos data."""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from test_icloud_intake import (intake, make_database, write_export, make_picture,
                                mirror_with_picture_hashes, hash_row)


def test_missing_decoder_cannot_clear_candidate(tmp_path,monkeypatch):
    jpg = make_picture(tmp_path/'shot.jpg',seed=19,quality=90)
    row = hash_row(jpg)
    row['phash'] = ['0123456789abcdef']
    monkeypatch.setattr(intake,'picture_hashes',lambda *a,**kw: [])
    result = mirror_with_picture_hashes(tmp_path,jpg,[row])
    assert result['unresolved'] == 1
    assert result['accepted'] == 0


@pytest.mark.skipif(not shutil.which('zsh'),reason='requires zsh')
def test_runner_gap_recovery_replay(tmp_path):
    db=tmp_path/'Photos.sqlite'
    make_database(db,[('roof',0,0,0),('late',0,0,0),('hidden',0,0,1)])
    source=tmp_path/'b'
    dest=tmp_path/'a'
    intake.export_items(db,source,one='roof',exporter=write_export)
    # Only transport is replaced. Run the actual selection SQL and mirror CLI.
    for name,code in {
        'ssh':"""import os,sqlite3,sys,shlex
cmd=shlex.split(sys.argv[2])
if cmd[0]=='test':
    assert os.path.isfile(cmd[-1])
else:
    assert cmd[0]=='sqlite3'
    for row in sqlite3.connect(os.environ['DB']).execute(cmd[-1]):
        print(row[0])
""",
        'rsync':"""import shutil,sys,os
src=sys.argv[-2].split(':',1)[1]
dst=sys.argv[-1]
if os.path.isdir(src):
    shutil.copytree(src,dst,dirs_exist_ok=True)
else:
    shutil.copyfile(src,dst)
"""}.items():
        path=tmp_path/name
        path.write_text('#!'+sys.executable+'\n'+code)
        path.chmod(0o700)
    runner=Path(__file__).resolve().parents[1]/'scripts/mini_a/icloud_intake_runner.sh'
    def run():
        env=dict(os.environ,DB=str(db),HOME=str(tmp_path),MINI_B_HOST='fixture.invalid',
                 MINI_B_ICLOUD_ROOT=str(source),ICLOUD_INTAKE_ROOT=str(dest),
                 PATH=str(tmp_path)+os.pathsep+os.environ['PATH'])
        return subprocess.run(['zsh',str(runner)],env=env,capture_output=True,text=True,timeout=15)
    first=run()
    assert first.returncode != 0 and '"unresolved": 1' in first.stdout, first
    assert not (dest/'COMPLETE').exists()
    intake.export_items(db,source,one='late',exporter=write_export)
    second=run()
    assert second.returncode == 0 and (dest/'COMPLETE').is_file(), second
    third=run()
    assert third.returncode==0 and '"skipped": 2' in third.stdout, third
    folders=list((dest/'accepted').iterdir())
    assert len(folders)==2
    for folder in folders:
        item=json.loads((folder/'identity.json').read_text())['item_id']
        assert item in {'roof','late'}
        assert (folder/'photo.jpg').read_bytes()==('image-'+item).encode()
