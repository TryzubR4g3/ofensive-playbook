$killSoap = @"
<xml version="1.0" encoding="utf-8">
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
    <soap:Body>
        <KillProcess xmlns="http://tempuri.org/">
            <processName>notepad</processName>
        </KillProcess>
    </soap:Body>
</soap:Envelope>
"@

$headers = @{
    "SOAPAction" = "http://tempuri.org/IMonitoringService/KillProcess"
}

$response = Invoke-RestMethod -Uri "http://localhost:8000/MonitorService" `
    -Method Post `
    -ContentType "text/xml; charset=utf-8" `
    -Body $killSoap `
    -Headers $headers

Write-Host "[+] KillProcess executed!" -ForegroundColor Green
