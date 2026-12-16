#!/bin/bash
set -e
cd extras/zcm
p="$PWD/../root/usr"
export CPATH="$p/include:$p/include/x86_64-linux-gnu"
export LIBRARY_PATH="$p/lib/x86_64-linux-gnu"
export LD_LIBRARY_PATH="$LIBRARY_PATH"
python3 waf configure --prefix="$p" --use-udp --use-ipcshm --use-elf
python3 waf install -j "$1"
