# setup_db.ps1 - MySQL database setup for CloudLib

$mysqlPath = "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
$schemaFile = "database/schema.sql"
$seedFile = "database/seed_data.sql"

Write-Host "================================"
Write-Host "CloudLib Database Setup"
Write-Host "================================"

# Ask for MySQL root password
$password = Read-Host -Prompt "Enter your MySQL root password" -AsSecureString
$plainPassword = [System.Net.NetworkCredential]::new("", $password).Password

Write-Host "Importing schema..."
Get-Content $schemaFile | & $mysqlPath -u root "-p$plainPassword" library_db

Write-Host "Importing seed data..."
Get-Content $seedFile | & $mysqlPath -u root "-p$plainPassword" library_db

Write-Host "`n✓ Database setup complete!"
Write-Host "You can now run: python run.py"
