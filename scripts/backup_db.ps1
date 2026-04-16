param(
  [string]$Container = "st_billing_db",
  [string]$User = "st_user",
  [string]$Database = "st_billing",
  [string]$OutputFile = "backup_$(Get-Date -Format yyyyMMdd_HHmmss).sql"
)

docker exec -t $Container pg_dump -U $User $Database > $OutputFile
Write-Output "Backup generado: $OutputFile"
