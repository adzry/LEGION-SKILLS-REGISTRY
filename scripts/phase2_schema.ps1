$base = 'http://localhost:8100'

$queries = @(
    'CREATE CONSTRAINT target_domain IF NOT EXISTS FOR (t:Target) REQUIRE t.domain IS UNIQUE',
    'CREATE CONSTRAINT subdomain_fqdn IF NOT EXISTS FOR (s:Subdomain) REQUIRE s.fqdn IS UNIQUE',
    'CREATE CONSTRAINT vuln_id IF NOT EXISTS FOR (v:Vulnerability) REQUIRE v.id IS UNIQUE',
    'CREATE INDEX subdomain_status IF NOT EXISTS FOR (s:Subdomain) ON (s.status)',
    'CREATE INDEX vuln_severity IF NOT EXISTS FOR (v:Vulnerability) ON (v.severity)',
    'CREATE INDEX port_number IF NOT EXISTS FOR (p:Port) ON (p.number)'
)

foreach ($q in $queries) {
    try {
        $body = @{ cypher = $q } | ConvertTo-Json
        $r = Invoke-WebRequest -Uri "$base/query" -Method POST -Body $body -ContentType 'application/json' -UseBasicParsing -TimeoutSec 10
        Write-Host "[OK] $($q.Substring(0,50))"
    } catch {
        Write-Host "[ERR] $($q.Substring(0,50)) => $($_.Exception.Message)"
    }
}

Write-Host "--- Schema done ---"
