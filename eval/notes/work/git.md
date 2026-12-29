# Git

## Undo the last commit
```bash
# keeps your changes
git reset --soft HEAD~1
```

## Find which change broke something
```bash
git bisect start
git bisect bad
git bisect good v1.2
```

## Clean up branches
`git fetch --prune` drops branches that were deleted on the server.
