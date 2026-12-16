"""Jammy Noetic installer. Run via ../install.sh."""
import argparse
import fcntl
import hashlib
import os
import platform
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from dependencies import host_dependencies, fetch_debs, extract_debs
from prepare import HERE, REPO, fetch, unpack, relocate, render

def memory_jobs():
    available = int(re.search(r'MemAvailable:\s+(\d+)', Path('/proc/meminfo').read_text())[1])
    return max(1,min(8,os.cpu_count() or 1,available//(4*1024*1024)))

def arguments():
    p=argparse.ArgumentParser(description='Ubuntu 22.04 / amd64 ROS1 Noetic 隔离安装')
    p.add_argument('--prefix',type=Path,default=Path.home()/'ros1_noetic')
    p.add_argument('--cache',type=Path,default=Path.home()/'.cache/noetic-jammy')
    p.add_argument('--jobs',type=int,default=memory_jobs())
    p.add_argument('--offline',action='store_true',help='只使用已校验的本地下载缓存')
    p.add_argument('--install-host-deps',action='store_true',help='允许 sudo apt-get 补装缺失的主机依赖')
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true',help='仅检查平台与主机依赖')
    mode.add_argument('--download-only',action='store_true')
    mode.add_argument('--prepare-only',action='store_true')
    mode.add_argument('--verify-only',action='store_true')
    return p.parse_args()

def identity(prefix):
    h=hashlib.sha256(str(prefix).encode())
    for file in sorted(REPO.rglob('*')):
        if not file.is_file() or any(x in file.parts for x in ['.git','__pycache__','results']):
            continue
        if file.suffix in {'.sh','.bash','.py','.json','.csv','.diff','.launch','.world','.rviz'} or file.name in {'noetic','panda','gazebo','host.txt'}:
            h.update(str(file.relative_to(REPO)).encode())
            h.update(file.read_bytes())
    return h.hexdigest()

def lock(folder):
    folder.mkdir(parents=True,exist_ok=True)
    handle=os.open(folder,os.O_RDONLY|os.O_DIRECTORY)
    fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
    return handle

def build(root,jobs):
    steps=[('base',['bash','build.sh']),('gui',['bash','gui/build.sh']),
           ('zcm',['bash',HERE/'zcm.sh',str(jobs)])]
    steps.extend((x,['bash',x+'/build.sh']) for x in ('plot','extras','plugins'))
    steps.extend((x,['bash','moveit/deps.sh',x]) for x in ('bootstrap','ruckig','eigenpy'))
    steps.extend((x,['bash',s]) for x,s in [('moveit','moveit/build.sh'),('libfranka','control/lib.sh'),
                                           ('control','control/build.sh'),('tutorials','tutorials/build.sh')])
    logs=root/'.build-logs'
    logs.mkdir(exist_ok=True)
    # Only job counts change on resume. Never replace the installed source tree.
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        render(Path(tmp),root,jobs)
        scripts = {str(p.relative_to(tmp)): p.read_text() for p in Path(tmp).rglob('*.sh')}
    for name,cmd in steps:
        done=logs/(name+'.ok')
        if done.exists():
            print('已完成',name)
            continue
        path=logs/(name+'.log')
        if name != 'zcm':
            # Run the repository build recipe with the requested parallelism;
            # keep local copies untouched when resuming.
            cmd=['bash','-c',scripts[cmd[1]],cmd[1],*cmd[2:]]
        print('编译',name,path,flush=True)
        with path.open('w') as out:
            result=subprocess.run(cmd,cwd=root,stdout=out,stderr=subprocess.STDOUT)
        if result.returncode:
            print('\n'.join(path.read_text(errors='replace').splitlines()[-25:]),file=sys.stderr)
            raise RuntimeError(f'{name} 失败，请查看 {path}，修复后用相同前缀重试')
        done.touch()

def verify(root):
    for cmd in [['bash',root/'smoke.sh'],['python3',HERE/'verify.py',root,REPO/'packages.csv']]:
        subprocess.run([root/'noetic',*cmd],cwd=root,check=True)

def main():
    a=arguments()
    if os.geteuid()==0 or platform.machine()!='x86_64' or platform.freedesktop_os_release().get('VERSION_ID')!='22.04' or platform.freedesktop_os_release()['ID']!='ubuntu':
        raise RuntimeError('请在 Ubuntu 22.04 amd64 上以普通用户执行，不要 sudo 整个脚本')
    root=a.prefix.expanduser().resolve()
    cache=a.cache.expanduser().resolve()
    if not re.fullmatch(r'/[A-Za-z0-9_./-]+',str(root)) or a.jobs<1:
        raise ValueError('请使用不含空格或特殊字符的路径及正整数 jobs')
    if root==REPO or root in REPO.parents or REPO in root.parents or cache==root or root in cache.parents or root==Path('/opt/ros') or Path('/opt/ros') in root.parents:
        raise ValueError('安装目录应与 Git 仓库、缓存和 /opt/ros 分离')
    print('安装路径',root,'并行数',a.jobs,flush=True)
    if a.check:
        host_dependencies()
        print('平台与主机依赖检查通过')
        return
    marker=root/'.noetic-jammy'
    version=identity(root)
    if not a.download_only and root.exists():
        if not marker.is_file() or marker.read_text()!=version:
            raise RuntimeError('拒绝覆盖已有目录或不同版本，请用 --prefix 指定新目录')
        lock(root)
        if not a.verify_only and not a.prepare_only:
            build(root,a.jobs)
        if not a.prepare_only:
            verify(root)
        return
    if a.verify_only:
        raise RuntimeError('未找到本安装器创建的工作区')
    if not a.download_only:
        host_dependencies(a.install_host_deps and not a.offline)
    lock(cache)
    print('下载并校验源码、PyArrow 与私有 deb',flush=True)
    fetch(cache,a.offline)
    fetch_debs(cache,a.offline)
    if a.download_only:
        print('缓存校验通过',cache)
        return
    root.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.noetic-',dir=root.parent) as tmp:
        stage=Path(tmp)/'workspace'
        stage.mkdir()
        extract_debs(cache,stage)
        unpack(cache,stage,root)
        relocate(stage,root)
        render(stage,root,a.jobs)
        (stage/marker.name).write_text(version)
        lock(stage)
        if root.exists():
            raise RuntimeError('目标已存在')
        stage.rename(root)
    print('工作区准备完成',root,flush=True)
    if not a.prepare_only:
        build(root,a.jobs)
        verify(root)
        print('安装及验证完成',root/'noetic')

if __name__=='__main__':
    try:
        main()
    except (RuntimeError,ValueError,OSError,subprocess.CalledProcessError) as error:
        sys.exit(str(error))
