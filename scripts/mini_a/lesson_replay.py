"""Offline CLI for already graded development comparisons. No inference."""
import argparse
import json
from pathlib import Path
from roof_eval import freeze_lesson, replay

if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('packet', help="Local JSON path, or 'demo' for a synthetic pair")
    cli.add_argument('--digest', help='Previously printed reference digest')
    cli.add_argument('--example', action='store_true', help='Print synthetic input template')
    args=cli.parse_args()
    if args.packet=='demo':
        from test_lesson_replay import example
        data=example()
        if args.example:
            print(json.dumps(data,indent=2))
            raise SystemExit
        print('SYNTHETIC DEMO ONLY')
        args.digest=args.digest or freeze_lesson(data)
    else:
        if args.example:
            cli.error('use demo for examples')
        data=json.loads(Path(args.packet).read_text())
    print(json.dumps(replay(data,args.digest) if args.digest else freeze_lesson(data),indent=2))
