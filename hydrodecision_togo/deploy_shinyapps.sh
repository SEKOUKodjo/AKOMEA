#!/usr/bin/env bash
# Deploiement de HydroDecision Togo sur shinyapps.io (macOS / Linux)
# Usage :  ./deploy_shinyapps.sh <nom-du-compte-shinyapps>
set -euo pipefail
COMPTE="${1:?Usage : ./deploy_shinyapps.sh <nom-du-compte-shinyapps>}"
cd "$(dirname "$0")"
rsconnect deploy shiny . --name "$COMPTE" --title hydrodecision-togo \
  --exclude "data/raw/**" --exclude "data_prep.py" --exclude "requirements-prep.txt" \
  --exclude "deploy_shinyapps.*" --exclude "README.md" --exclude "rsconnect-python/**"
