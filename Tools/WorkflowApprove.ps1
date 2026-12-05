param(
    [Parameter(Mandatory = $false)]
    [string]$PR
)

# Get the PR number
if (-not $PR) {
    # Let it pass
    Write-Host "No PR assigned."
    exit 0
} elseif ($PR -match '^https?://[^/]+/([^/]+/[^/]+)/pull/(\d+)') {
    $repo = $Matches[1]
    $number = $Matches[2]
} elseif ($PR -match '^#?(\d+)$') {
    $number = $Matches[1]
    $repo = $env:GITHUB_REPOSITORY
    if (-not $repo) { $repo = gh repo view --json nameWithOwner --jq .nameWithOwner }
} else {
    Write-Error "Not a PR: $PR"
    exit 1
}

$done = @()
$failed = 0
$quiet = 0     # looks in a row with nothing new, after the first approval

for ($i = 0; $i -lt 12; $i++) {
    # The newest commit of the PR
    $sha = gh pr view $number --repo $repo --json headRefOid --jq .headRefOid
    if (-not $sha) {
        Write-Error "Cannot read PR #$number"
        exit 1
    }

    $runs = (gh api "repos/$repo/actions/runs?status=action_required&event=pull_request&head_sha=$sha" | ConvertFrom-Json).workflow_runs
    $new = @($runs | Where-Object { $done -notcontains $_.id })

    foreach ($run in $new) {
        gh api -X POST "repos/$repo/actions/runs/$($run.id)/approve" | Out-Null
        if ($LASTEXITCODE -eq 0) {
            Write-Host "Approved #$($run.id)$($run.run_number)$($run.run_attempt) ($($run.name))"
        } else {
            Write-Warning "Could not approve #$($run.id)$($run.run_number)$($run.run_attempt) ($($run.name))"
            $failed++
        }
        $done += $run.id
    }

    # Stop when it approved something and nothing new showed up for 20 seconds
    if ($new.Count -gt 0) { $quiet = 0 } elseif ($done.Count -gt 0) { $quiet++ }
    if ($quiet -ge 4) { break }

    Start-Sleep -Seconds 5
}

if ($done.Count -eq 0) { Write-Host "No runs waiting for approval on PR #$number" }
if ($failed -gt 0) { exit 1 }
