"""Keep ROS-sensitive packages out of dpkg. Only add missing host prerequisites."""
import csv
import json
from pathlib import Path
import subprocess
import tempfile
import concurrent.futures
from prepare import HERE, REPO, digest

DEBS=json.loads((HERE/'debs.json').read_text())


def host_dependencies(apply=False):
    status=subprocess.check_output(['dpkg-query','-W','-f=${Package} ${db:Status-Status}\n'],text=True)
    installed={line.split()[0] for line in status.splitlines() if line.endswith(' installed')}
    required=set((HERE/'host.txt').read_text().split())
    for base in ['python3-rospkg','python3-catkin-pkg']:
        if base+'-modules' not in installed:
            required.add(base)
    missing=sorted(required-installed)
    if not missing:
        return
    print('缺少主机依赖:',*missing,flush=True)
    if not apply:
        raise RuntimeError('请安装缺失依赖或使用 --install-host-deps')
    # Simulate the same transaction and reject any removal, upgrade or ROS package.
    args=['apt-get','--no-install-recommends','--no-remove','--no-upgrade','install',*missing]
    plan=subprocess.check_output([*args,'-s'],text=True)
    for line in plan.splitlines():
        if line.startswith(('Remv ','Purg ')) or (line.startswith('Inst ') and
            (line.split()[1].split(':')[0] in installed or line.split()[1].startswith('ros-') or '[' in line.split('(')[0])):
            raise RuntimeError('APT 需要更改已有软件或 ROS，已停止: '+line)
    subprocess.run(['sudo',*args,'-y'],check=True)


def fetch_debs(cache,offline):
    def get(name):
        suffix,checksum=DEBS[name]
        path=cache/(name+'.deb')
        if path.exists() and digest(path)==checksum:
            return
        if offline:
            raise RuntimeError('缺少有效的离线依赖 '+name)
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            # Try the configured local Ubuntu mirror first.
            proc=subprocess.run(['apt-get','-o','Acquire::Retries=1','download',name],
                cwd=tmp,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            files=list(Path(tmp).glob('*.deb'))
            if proc.returncode==0 and len(files)==1 and digest(files[0])==checksum:
                files[0].replace(path)
                return
            for mirror in ['https://archive.ubuntu.com/ubuntu','https://snapshot.ubuntu.com/ubuntu/20261216T000000Z']:
                f=Path(tmp)/'download'
                proc=subprocess.run(['curl','-fsSL','--proto','=https','--retry','2','--max-time','180',
                                     mirror+'/pool/'+suffix,'-o',f])
                if proc.returncode==0 and digest(f)==checksum:
                    f.replace(path)
                    return
        raise RuntimeError('无法获取匹配 SHA-256 的 Ubuntu 包: '+name)
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        list(pool.map(get,DEBS))


def extract_debs(cache,stage):
    with (REPO/'private-debs.csv').open() as stream:
        for row in csv.DictReader(stream):
            name=row['archive'].split('_')[0]
            src=cache/(name+'.deb')
            if digest(src)!=DEBS[name][1]:
                raise RuntimeError('deb 校验失败: '+name)
            dest=stage/row['layer']/('sysroot' if row['layer']=='.' else 'root')
            dest.mkdir(parents=True,exist_ok=True)
            subprocess.run(['dpkg-deb','-x',src,dest],check=True)
