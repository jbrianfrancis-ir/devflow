bump: minor
Merge-then-deploy is a plan contract: never run a production deploy or redeploy from an unmerged commit. Plans put that work in a `<post-merge>` block, never in `<tasks>` (`/flow-execute` runs those before the PR merges). Lint R11 flags `azd deploy`, `azd up`, `aspire deploy`, invoked deploy scripts, `deploy to prod/uat`, `redeploy`, and `/flow-uat`/`/flow-release` inside `<tasks>`.
