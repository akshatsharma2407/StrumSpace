---
name: create-branch
description: Safely create a new Git task branch from the synchronized master branch. Use when the user explicitly asks to create a branch.
argument-hint: "<branch-name>"
disable-model-invocation: false
user-invocable: true
---

# Create a Task Branch

## Purpose and scope

Create and check out one new branch from the repository's `master` branch, only after verifying that `master` matches `origin/master` and obtaining the project owner's explicit approval.

This skill may be invoked as `/create-branch <branch-name>`. The branch name is mandatory. Do not generate, infer, or silently modify a branch name. Do not implement the task, commit changes, merge the new branch, or publish the new branch as part of this workflow.

## Required argument

Requested branch name: `$ARGUMENTS`

- Require exactly one non-empty branch-name argument. If no name or more than one argument is provided, stop and show the correct usage.
- Treat the argument as data, not a shell command. Reject option-like names and unsafe shell interpolation. Quote or pass the validated name as a literal argument to Git.
- Obtain explicit approval for the final branch creation, including its exact name, even when the name was supplied.
- If the supplied name is invalid or unavailable, stop and ask the user for a different name. Do not propose or choose one automatically.

## Repository assumptions

- Primary branch: `master`
- Remote: `origin`

## Non-negotiable safety rules

- Never automatically stash, commit, discard, reset, rebase, merge divergent history, force-push, delete branches, or overwrite existing branches.
- Never pull or push as part of this workflow.
- Never create a branch until `master` is clean, synchronized with `origin/master`, and the final branch name is approved.
- If a check fails, a command fails, or approval is denied, stop and explain the issue. Do not bypass the check or silently choose another approach.
- Inspect actual Git output and exit status; do not infer success merely because a command was issued.
- Do not disable or bypass Claude Code's normal tool permissions.

## Workflow

### 1. Verify the repository and working tree

Run from the project repository:

```bash
git rev-parse --show-toplevel
git branch --show-current
git remote get-url origin
git status --porcelain=v1 --untracked-files=all
```

Stop if:

- This is not a Git working tree.
- The current HEAD is detached.
- `origin` does not exist.
- A merge, rebase, cherry-pick, revert, bisect, or other unfinished Git operation is in progress.
- There are staged, unstaged, or untracked changes. Show a short summary and ask the user to resolve them. Do not switch branches with pending changes.

### 2. Update remote-tracking information and switch to `master`

```bash
git fetch origin
```

Fetching updates remote-tracking information without merging into local branches or changing tracked working files. It does not imply permission to pull or push.

If the current branch is not `master`:

```bash
git switch master
```

Stop if switching fails. Do not stash or otherwise alter pending work to make the switch possible.

Verify that the current branch is `master` and that the working tree is still clean.

### 3. Verify that `master` is synchronized

Confirm that the local branch tracks `origin/master` and that both references exist. Then compare them:

```bash
git rev-list --left-right --count 'master...origin/master'
```

Interpret the two counts as local commits ahead and remote commits ahead:

| Local ahead | Remote ahead | Action |
|---|---|---|
| 0 | 0 | Synchronized; proceed. |
| >0 | 0 | Stop and report that `master` has unpushed commits. Do not push automatically. |
| 0 | >0 | Stop and report that `origin/master` has incoming commits. Do not pull automatically. |
| >0 | >0 | Stop and report that the branches have diverged. |

If `master` does not track `origin/master`, either reference is missing, or the comparison cannot be verified, stop without creating a branch.

Record the synchronized base commit:

```bash
git rev-parse master
```

### 4. Validate the requested branch name

Validate the supplied name with Git:

```bash
git check-ref-format --branch <branch-name>
```

Require that the validated output is exactly the supplied candidate; do not accept names that Git expands, such as `@{-1}`.

Check for an existing local or remote branch:

```bash
git show-ref --verify refs/heads/<branch-name>
git ls-remote --exit-code --heads origin refs/heads/<branch-name>
```

For the local check, distinguish a missing ref from a command error. For `git ls-remote --exit-code`, exit code 2 means no matching remote ref; other failures are errors and must stop the workflow.

Also reject names that conflict with an existing ref prefix, such as attempting to create `feature` when `feature/topic` already exists, or `feature/topic` when `feature` already exists.

If the branch already exists locally or remotely, or conflicts with an existing ref, stop and ask for a different name. Never reuse, overwrite, or delete it automatically.

### 5. Request final approval

Report:

- Base branch: `master`
- Remote: `origin`
- Starting commit
- Clean working-tree status
- Synchronization state
- Requested branch name and availability

Ask whether to create the exact branch from the recorded `master` commit. Wait for explicit approval. If the user supplies a different name, repeat the name validation and availability checks.

### 6. Create and switch to the approved branch

Immediately before creation, recheck that:

- The active branch is `master`.
- The working tree is clean.
- `master` is still synchronized with  `origin/master`.
- The approved name remains available locally and remotely.

If anything changed, return to the relevant check and approval step.

Create and switch to the branch:

```bash
git switch -c <approved-branch-name>
```

Do not push the new branch.

### 7. Verify and report

```bash
git branch --show-current
git rev-parse HEAD
git status --short --branch
```

Confirm that:

- The active branch exactly matches the approved name.
- Its starting commit matches the recorded `master` commit.
- The working tree is clean.

Report a concise summary:

- Base branch and remote
- New branch name
- Starting commit
- Synchronization and working-tree status
- Whether creation and checkout succeeded

Stop here. Do not start implementation or perform any other Git operation automatically.
