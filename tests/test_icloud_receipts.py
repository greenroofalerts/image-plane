"""Local ref 248 regression cases. Never connect to Photos or SSH."""
import json
import shutil
import subprocess
from pathlib import Path
import pytest
from test_icloud_intake import intake, make_database, write_export


def mirror_args(tmp_path):
    return ['mirror','--source-root',str(tmp_path/'b'),'--destination-root',str(tmp_path/'a'),
            '--expected-items-file',str(tmp_path/'expected'),'--write-complete']


def prepare(tmp_path):
    db = tmp_path/'Photos.sqlite'
    make_database(db, [('one',0,0,0)])
    intake.export_items(db,tmp_path/'b',exporter=write_export)
    (tmp_path/'expected').write_text('one\n')
    assert intake.main(mirror_args(tmp_path)) == 0
    return tmp_path/'a'/'accepted'/intake.safe_item_id('one')


def test_missing_export_fails_then_recovers(tmp_path):
    prepare(tmp_path)
    (tmp_path/'expected').write_text('one\ntwo\n')
    assert intake.main(mirror_args(tmp_path)) != 0
    assert not (tmp_path/'a'/'COMPLETE').exists()
    db = tmp_path/'more.sqlite'
    make_database(db, [('one',0,0,0), ('two',0,0,0)])
    assert intake.export_items(db,tmp_path/'b',exporter=write_export)['skipped'] == 1
    assert intake.main(mirror_args(tmp_path)) == 0
    assert (tmp_path/'a'/'COMPLETE').exists()
    assert len(list((tmp_path/'a'/'accepted').iterdir())) == 2


def test_cli_failed_export(monkeypatch,tmp_path):
    monkeypatch.setattr(intake,'export_items',lambda *a,**kw: {'failed':1,'eligible':1})
    assert intake.main(['export','--root',str(tmp_path)]) != 0


def test_missing_requested_id(tmp_path):
    db = tmp_path/'Photos.sqlite'
    make_database(db,[('hidden',0,0,1)])
    assert intake.main(['export','--database',str(db),'--root',str(tmp_path/'b'),'--one','hidden']) != 0


def test_replay_repairs_missing_identity(tmp_path):
    folder = prepare(tmp_path)
    (folder/'identity.json').rename(tmp_path/'old.json')
    assert intake.main(mirror_args(tmp_path)) == 0
    assert (folder/'identity.json').is_file()
    assert json.loads((folder/'identity.json').read_text())['item_id'] == 'one'


def test_keeps_every_summary(tmp_path,monkeypatch):
    from datetime import datetime, timezone
    frozen = datetime.now(timezone.utc)
    class Fixed:
        @staticmethod
        def now(tz):
            return frozen
    monkeypatch.setattr(intake,'datetime',Fixed)
    prepare(tmp_path)
    assert intake.main(mirror_args(tmp_path)) == 0
    assert len(list((tmp_path/'a').glob('summary-*.json'))) == 2


@pytest.mark.skipif(not shutil.which('zsh'),reason='requires zsh')
def test_command_does_not_mask_failure(tmp_path):
    original = Path(__file__).resolve().parents[1]/'scripts/mini_b/photo-export-photos.command'
    script = tmp_path/'export.command'
    script.write_text(original.read_text().replace('/usr/bin/python3 "$SCRIPT"','/usr/bin/false'))
    result = subprocess.run(['zsh',str(script)],env={'HOME':str(tmp_path),'PATH':'/bin:/usr/bin'})
    assert result.returncode != 0
