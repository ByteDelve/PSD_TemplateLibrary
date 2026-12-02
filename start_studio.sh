#!/bin/bash
cd "$(dirname "$0")"
echo "打开 http://127.0.0.1:8899/studio.html"
python3 -m http.server 8899 --bind 127.0.0.1