Get-ChildItem -Path "HKLM:\SYSTEM\CurrentControlSet\Services" |
    ForEach-Object {
        $imagePath = (Get-ItemProperty -Path $_.PSPath -Name "ImagePath" -ErrorAction SilentlyContinue).ImagePath
        if ($imagePath -like "*nssm*") {
            Write-Host "Service: $($_.PSChildName)" -ForegroundColor Yellow
            Write-Host "ImagePath: $imagePath" -ForegroundColor White
            Write-Host ""
        }
    }
