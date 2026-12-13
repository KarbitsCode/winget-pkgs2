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
$free = 0      # looks in a row where every run had already started on its own

# The newest commit of the PR
$sha = gh pr view $number --repo $repo --json headRefOid --jq .headRefOid
if (-not $sha) {
    Write-Error "Cannot read PR #$number"
    exit 1
}

# At most 8 times (~25 seconds)
for ($i = 0; $i -lt 8; $i++) {
    $runs = @((gh api "repos/$repo/actions/runs?event=pull_request&head_sha=$sha&per_page=100" | ConvertFrom-Json).workflow_runs)
    $new = @($runs | Where-Object { $_.status -eq 'action_required' -and $done -notcontains $_.id })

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

    # Nothing needs approval only when every run is already running or finished,
    # and that stays true for 3 looks in a row. A run that is still queued, or a
    # workflow that has not been created yet can still show up as waiting
    $started = @($runs | Where-Object { $_.status -in 'in_progress', 'completed' })
    if ($done.Count -eq 0 -and $runs.Count -gt 0 -and $started.Count -eq $runs.Count) { $free++ } else { $free = 0 }
    if ($free -ge 3) { break }

    # Stop when it approved something and nothing new showed up for about 9 seconds
    if ($new.Count -gt 0) { $quiet = 0 } elseif ($done.Count -gt 0) { $quiet++ }
    if ($quiet -ge 3) { break }

    Start-Sleep -Seconds 2
}

if ($done.Count -eq 0) { Write-Host "No runs waiting for approval on PR #$number" }
if ($failed -gt 0) { exit 1 }
