"""Fetch pinned inputs and reconstruct the selected Noetic source trees."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import zipfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
SOURCES = json.loads((HERE/'sources.json').read_text())
LAYOUT = json.loads((HERE/'layout.json').read_text())
LAYERS = ('gui','plot','extras','plugins','moveit','control','tutorials')


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(2**20), b''):
            h.update(block)
    return h.hexdigest()


def fetch(cache, offline):
    def download(row):
        path = cache/row['name']
        if path.is_file() and digest(path) == row['sha256']:
            return
        if offline:
            raise RuntimeError(f'离线缓存缺失或校验失败: {path}')
        part = path.with_suffix(path.suffix+'.part')
        subprocess.run(['curl','--proto','=https','--proto-redir','=https','-fsSL',
                        '--retry','3','--connect-timeout','15','--max-time','600',
                        '-o',part,row['url']], check=True)
        if digest(part) != row['sha256']:
            raise RuntimeError(f'SHA-256 校验失败: {path.name}')
        part.replace(path)
        print('SHA256 OK', path.name, flush=True)
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        list(pool.map(download,{r["name"]: r for r in SOURCES}.values()))


def unpack(cache, stage, prefix):
    for row in SOURCES:
        src, dest = cache/row['name'], stage/row['target']
        if digest(src) != row['sha256']:
            raise RuntimeError(f'输入已改变: {src}')
        dest.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix == '.zip':
            shutil.copyfile(src,dest)
        elif src.suffix == '.whl':
            with zipfile.ZipFile(src) as wheel:
                wheel.extractall(dest)
        else:
            dest.mkdir()
            subprocess.run(['tar','--no-same-owner','-xzf',src,'--strip-components=1','-C',dest],check=True)
    for dest, src in LAYOUT['copy'].items():
        shutil.copytree(stage/src,stage/dest,symlinks=True)
    for path in LAYOUT['ignore']:
        (stage/path).touch()
    patch = (HERE/'jammy.diff').read_text().replace('@WORKSPACE@',str(prefix))
    subprocess.run(['patch','--batch','-p1','--fuzz=0'],cwd=stage,input=patch,text=True,check=True)
    (stage/'src/CMakeLists.txt').symlink_to('catkin/cmake/toplevel.cmake')


def relocate(stage,prefix):
    rosver = stage/'sysroot/usr/bin/rosversion'
    rosver.write_text('#!/usr/bin/python3\nfrom rospkg.rosversion import main\nraise SystemExit(main())\n')
    rosver.chmod(0o755)
    gui = stage/'gui/root/usr'
    lib = gui/'lib/x86_64-linux-gnu'
    for path in (lib/'pkgconfig').glob('*.pc'):
        if not path.is_symlink():
            path.write_text(path.read_text().replace('prefix=/usr',f'prefix={prefix}/gui/root/usr'))
    for path in (gui/'share').glob('gazebo*/setup.sh'):
        path.write_text(path.read_text().replace('OGRE_RESOURCE_PATH=/usr/', 'OGRE_RESOURCE_PATH=${installPrefix}/'))
    path = lib/'cmake/fcl/fcl-targets.cmake'
    path.write_text(path.read_text().replace('/usr/lib/x86_64-linux-gnu/libccd.so',
                                             '${_IMPORT_PREFIX}/lib/x86_64-linux-gnu/libccd.so'))
    proto = lib/'libprotobuf.so'
    if proto.is_symlink() and not proto.exists():
        proto.unlink()
        proto.symlink_to('/usr/lib/x86_64-linux-gnu/libprotobuf.so.23')
    for name in ('fonts/arial.ttf','gui/fonts/DejaVuSans.ttf'):
        font = gui/'share/gazebo-11/media'/name
        font.unlink(missing_ok=True)
        font.symlink_to('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
    for pkg in ('Arrow','Parquet'):
        cm = stage/f'extras/root/usr/lib/cmake/{pkg}/{pkg}Config.cmake'
        cm.parent.mkdir(exist_ok=True, parents=True)
        base = prefix/'extras/arrow/pyarrow'
        extra = ';${ARROW_SHARED_LIB}' if pkg=='Parquet' else ''
        cm.write_text(f'set({pkg.upper()}_INCLUDE_DIR "{base}/include")\n'
                      f'set({pkg.upper()}_SHARED_LIB "{base}/lib{pkg.lower()}.so.1601{extra}")\n')
    (stage/'plot/bin').mkdir(exist_ok=True)
    (stage/'plot/bin/plotjuggler').symlink_to('../install/lib/plotjuggler/plotjuggler')


def render(stage,prefix,jobs):
    import re
    paths=['noetic','noetic.bash','build.sh','clean.sh','smoke.sh','moveit/deps.sh',
           'control/lib.sh','control/panda','extras/optional.sh','plot/grab.py']
    for layer in LAYERS:
        paths.extend(f'{layer}/{name}' for name in ('activate.bash','env.sh','build.sh')
                     if (REPO/layer/name).exists())
    for path in (REPO/'tutorials').rglob('*'):
        if path.is_file() and (path.suffix in ('.launch','.py','.sh','.world','.rviz')
                               or path.name in ('panda','gazebo','revision')) and 'results' not in path.parts:
            paths.append(str(path.relative_to(REPO)))
    for rel in set(paths):
        template=REPO/rel
        out=stage/rel
        out.parent.mkdir(exist_ok=True,parents=True)
        s=template.read_text().replace('$HOME/ros1_noetic',str(prefix)).replace('~/ros1_noetic',str(prefix))
        if rel.endswith('.sh'):
            s=re.sub(r'-j(\d+)',lambda m:'-j'+str(min(int(m[1]),jobs)),s)
            s=s.replace('-l16','').replace('-l15','')
        out.write_text(s)
        out.chmod(0o755 if template.stat().st_mode & 0o111 else 0o644)
