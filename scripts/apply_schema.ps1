$creds = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("neo4j:legion_secret"))
$headers = @{
    "Content-Type" = "application/json"
    "Authorization" = "Basic $creds"
}
$base = "http://localhost:7474/db/neo4j/tx/commit"

$constraints = @(
    "CREATE CONSTRAINT domain_fqdn IF NOT EXISTS FOR (n:Domain) REQUIRE n.fqdn IS UNIQUE",
    "CREATE CONSTRAINT ip_addr IF NOT EXISTS FOR (n:IP) REQUIRE n.address IS UNIQUE",
    "CREATE CONSTRAINT vuln_id IF NOT EXISTS FOR (n:Vulnerability) REQUIRE n.cve_id IS UNIQUE",
    "CREATE CONSTRAINT identity_target IF NOT EXISTS FOR (n:Identity) REQUIRE n.target IS UNIQUE",
    "CREATE CONSTRAINT mission_id IF NOT EXISTS FOR (n:Mission) REQUIRE n.mission_id IS UNIQUE"
)

$indexes = @(
    "CREATE INDEX domain_risk IF NOT EXISTS FOR (n:Domain) ON (n.risk_score)",
    "CREATE INDEX vuln_cvss IF NOT EXISTS FOR (n:Vulnerability) ON (n.cvss)",
    "CREATE INDEX service_port IF NOT EXISTS FOR (n:Service) ON (n.port)",
    "CREATE INDEX mission_status IF NOT EXISTS FOR (n:Mission) ON (n.status)"
)

$all = $constraints + $indexes
$failed = 0

foreach ($stmt in $all) {
    $body = @{ statements = @(@{ statement = $stmt }) } | ConvertTo-Json -Depth 5
    try {
        $r = Invoke-RestMethod -Uri $base -Method POST -Headers $headers -Body $body -ErrorAction Stop
        if ($r.errors.Count -gt 0) {
            Write-Host "WARN: $($r.errors[0].message) — $stmt"
        } else {
            Write-Host "OK: $stmt"
        }
    } catch {
        Write-Host "FAIL: $stmt — $_"
        $failed++
    }
}

Write-Host ""
Write-Host "Schema applied. Failures: $failed"
