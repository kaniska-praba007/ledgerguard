# Rebase and renumber a migration

```
Branch <name> adds a migration, and origin/main has since added one with the same number.
1. git fetch origin, then rebase this branch on origin/main. Resolve conflicts; keep both changes.
2. Rename our file in backend/alembic/versions/ to the next free number. Update its
   `revision`, `down_revision`, the docstring header, and any test that names the old number.
   Never edit a migration that is already on main.
3. Check there is one head: uv run --directory backend python -m alembic heads
4. Run `just test`, and `just test-db` against this worktree's own test branch.
Ask me before pushing: the branch history changed, and force-push is blocked.
If a force-push would be needed, merge origin/main instead of rebasing.
```
