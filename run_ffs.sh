#!/bin/bash
# Updated path for your environment
python3 "$(dirname "$0")/ffs_py3.py" -f "$(dirname "$0")/OSTEP_Persistence/code/ffs/examples/in.largefile" -L 4 -c
