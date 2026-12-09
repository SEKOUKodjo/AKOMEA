# Deploiement de HydroDecision Togo sur shinyapps.io (Windows / PowerShell)
# Usage :  .\deploy_shinyapps.ps1 <nom-du-compte-shinyapps>
param([Parameter(Mandatory = $true)][string]$Compte)
Set-Location $PSScriptRoot
rsconnect deploy shiny . --name $Compte --title hydrodecision-togo `
  --exclude "data/raw/**" --exclude "data_prep.py" --exclude "requirements-prep.txt" `
  --exclude "deploy_shinyapps.*" --exclude "README.md" --exclude "rsconnect-python/**"
