#!/usr/bin/env bash
set -euo pipefail

python3 -m dataeval examples/sample_traffic_dataset/manifest.json -o reports/latest-report.json
