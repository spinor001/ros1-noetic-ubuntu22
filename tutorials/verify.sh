#!/bin/bash
set -e
cd "$HOME/ros1_noetic/tutorials"
exec ../noetic xvfb-run -a -s '-screen 0 1600x1000x24' timeout -k 30 250 python3 verify.py
