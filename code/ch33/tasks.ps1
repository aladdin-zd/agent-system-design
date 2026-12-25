# tasks.ps1 - The Unified Monorepo CLI

param (
    [Parameter(Mandatory=$true)]
    [ValidateSet("setup", "check", "test", "redteam", "eval", "build")]
    [string]$Command
)

#Requires -Version 7.4
$ErrorActionPreference = "Stop"
# A native tool that exits non-zero (cargo, uv, pnpm) also stops the script
$PSNativeCommandUseErrorActionPreference = $true

switch ($Command) {
    "setup" {
        Write-Host "--> Initializing environment dependencies..." -ForegroundColor Cyan
        cargo --version; uv --version; pnpm --version
        python protocol/codegen.py
        pnpm install --prefix app/ui
    }

    "check" {
        Write-Host "--> Running lint & type checks..." -ForegroundColor Cyan
        cargo clippy --workspace --all-targets -- -D warnings
        cargo fmt --all -- --check
        uv run ruff check runtime/
        uv run ruff format --check runtime/
        pnpm --prefix app/ui run tsc --noEmit
        cargo deny check licenses
        uv run pip-licenses --fail-on="AGPL;Affero;GPL" --partial-match
    }

    "test" {
        Write-Host "--> Executing Rust & Python unit test suites..." -ForegroundColor Cyan
        cargo test --workspace
        uv run pytest runtime/tests/
    }

    "redteam" {
        Write-Host "--> Running automated security penetration suite..." -ForegroundColor Red
        cargo run -p cli -- redteam --suite redteam/path_escape/
        cargo run -p cli -- redteam --suite redteam/sandbox_abuse/
    }

    "eval" {
        Write-Host "--> Running document audit benchmarks..." -ForegroundColor Yellow
        cargo run -p cli -- eval --tasks evals/tasks/ --report evals/results/
    }

    "build" {
        Write-Host "--> Compiling the Windows MSI installer..." -ForegroundColor Green
        pnpm --prefix app/ui build
        cargo tauri build
    }
}
