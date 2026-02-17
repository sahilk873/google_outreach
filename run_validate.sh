#!/usr/bin/env bash
# Smallest possible run to validate the pipeline (one discovery run, max 1 email).
cd "$(dirname "$0")"
python main.py -c outreach.validate.yaml
