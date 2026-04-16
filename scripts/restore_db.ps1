param(
  [string]$Container = "st_billing_db",
  [string]$User = "st_user",
  [string]$Database = "st_billing",
  [Parameter(Mandatory=$true)]
  [string]$BackupFile
)

if (-Not (Test-Path $BackupFile)) {
  Write-Error "No existe el archivo: $BackupFile"
  exit 1
}

Get-Content $BackupFile | docker exec -i $Container psql -U $User -d $Database
Write-Output "Restauracion completada desde: $BackupFile"
