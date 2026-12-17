"""Build DeskPet from a clean checkout. Run from any working directory."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import zipfile

APP = Path(__file__).resolve().parent
DIST = APP.parent / 'dist'


def run(*args):
    subprocess.run(args, cwd=APP, check=True, env=dict(os.environ, PYTHONUTF8='1'))


def py(script, *args):
    run(sys.executable, '-X', 'utf8', '-B', script, *args)


def archive(name, files):
    output = DIST / name
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED, compresslevel=4) as z:
        for src, dst in files:
            z.write(src, str(dst))
    with zipfile.ZipFile(output) as z:
        bad = z.testzip()
        if bad:
            raise ValueError('Bad zip member: ' + bad)
    print(output, flush=True)


def archive_mac(bundle, readme):
    # ZipFile sets the UTF-8 filename flag and carries the executable's Unix mode.
    files = [(p, p.relative_to(bundle.parent)) for p in sorted(bundle.rglob('*')) if p.is_file()]
    if not (bundle / 'Contents/MacOS/JinxPet').is_file():
        raise FileNotFoundError(bundle)
    archive('DeskPet-macOS-universal.zip', [*files, (readme, 'README.txt')])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', choices=('windows', 'mac', 'web', 'art', 'assets'))
    parser.add_argument('--jobs', type=int, default=4, help='Parallel sprite generation jobs')
    parser.add_argument('--reuse', action='store_true', help='Use a previous full build; omit after changing the engine')
    args = parser.parse_args()
    if args.target == 'mac' and sys.platform != 'darwin':
        parser.error('Build macOS packages on a Mac with Swift command line tools.')
    if not args.reuse:
        py('engine/build.py', '--jobs', str(max(1, args.jobs)))
    elif not (APP / 'atlas/index.json').is_file():
        parser.error('No complete atlas. Run again without --reuse.')
    elif not (APP / 'glances/classic-stand.png').is_file():
        # Reusing a pre-v27 set of pose sheets is sufficient for the glances.
        py('engine/glances.py')
    py('verify.py')
    if args.target == 'assets':
        return
    DIST.mkdir(exist_ok=True)
    readme = APP.parent / 'docs/controls.txt'
    if args.target == 'windows':
        py('windows/build.py')
        exe = APP / 'windows/JinxPet48.exe'
        if os.name == 'nt':
            subprocess.run([exe, '--check'], check=True, timeout=240)
        archive('DeskPet-Windows-x64.zip', [(exe, exe.name), (readme, 'README.txt')])
    elif args.target == 'mac':
        run('bash', 'mac/build.sh', 'atlas')
        archive_mac(APP / 'mac/build/金克丝桌宠.app', readme)
    elif args.target == 'web':
        py('view/compile.py')
        py('view/closeup.py')
        files = [(APP/'preview.html','index.html'), (APP/'proof/Clove原画对照.html','Clove.html')]
        files.extend((p, p.relative_to(APP)) for p in sorted((APP/'preview-data').glob('*/*.js')))
        archive('DeskPet-Offline.zip', files)
    elif args.target == 'art':
        files = []
        files.extend((p, p.relative_to(APP)) for p in sorted((APP/'glances').glob('*.png')))
        for folder, suffix in [('keys', 'png'), ('webp', 'webp'), ('atlas', 'png')]:
            files.extend((p, p.relative_to(APP)) for p in sorted((APP/folder).glob('*/*.'+suffix)))
        files.append((APP/'atlas/index.json', 'atlas/index.json'))
        archive('DeskPet-Artwork.zip', files)


if __name__ == '__main__':
    main()
