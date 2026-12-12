#!/bin/sh
python3 setup.py
python3 web.py & python3 api.py & python3 scanner.py; wait
