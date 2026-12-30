import json
from pathlib import Path
import shutil
import sys
import pytest
from test_icloud_intake import make_database, make_picture, picture_exporter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/mini_b'))
import roof_photo_probe as probe

ONE='11111111-2222-3333-4444-555555555555'
OTHER='11111111-2222-3333-4444-666666666666'


def test_probe_scope_transfer_and_replay(tmp_path):
    db=tmp_path/'db'
    make_database(db,[(ONE,0,0,0),(OTHER,0,0,1),('receipt',0,0,0)])
    original=make_picture(tmp_path/'fixture.jpg',seed=22,quality=90)
    export=picture_exporter(original)
    with pytest.raises(RuntimeError,match='ineligible'):
        probe.source(OTHER,db,tmp_path/'b',export)
    folder=probe.source(ONE,db,tmp_path/'b',export)
    assert len(list((folder/'assets').iterdir()))==1
    staged=tmp_path/'stage'
    shutil.copytree(folder,staged)
    files,pictures=tmp_path/'files',tmp_path/'pics'
    dest=tmp_path/'a'
    with pytest.raises(RuntimeError,match='exclusion'):
        probe.receive(ONE,staged,dest,files,pictures)
    files.write_text(json.dumps({'sha256':'0'*64}))
    pictures.write_text(json.dumps({'name':'different.jpg','size':1,'phash':['0'*16]}))
    assert probe.receive(ONE,staged,dest,files,pictures)['newly_accepted']==1
    assert probe.receive(ONE,staged,dest,files,pictures)['newly_accepted']==0
    assert next(dest.rglob("photo.jpg")).read_bytes()==original.read_bytes()
    with pytest.raises(RuntimeError,match='scope'):
        probe.receive(OTHER,staged,dest,files,pictures)
    files.write_text(json.dumps({'sha256':probe.intake.sha256_file(original)}))
    with pytest.raises(RuntimeError,match='Held'):
        probe.receive(ONE,staged,dest,files,pictures)
    assert not list(dest.glob('*/accepted/*'))
    next(staged.rglob('photo.jpg')).write_bytes(b'truncated')
    with pytest.raises(RuntimeError,match='integrity'):
        probe.receive(ONE,staged,dest,files,pictures)
