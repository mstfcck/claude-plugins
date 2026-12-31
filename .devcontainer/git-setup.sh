#!/usr/bin/env bash
# Let git push with the GitHub CLI login and commit as that GitHub user. Runs on every container start.
# The login is kept in the shared gh-config volume: run `gh auth login` once in any project container.
# Does nothing until then, and never fails the container start. Safe to run again.
if ! gh auth status --hostname github.com >/dev/null 2>&1; then
  echo "git-setup: gh is not logged in; skipped. Log in once: gh auth login --hostname github.com --git-protocol https --web"
  exit 0
fi
gh auth setup-git --hostname github.com || exit 0
# Commit identity: the GitHub login and its private noreply address.
if user="$(gh api user --jq "\"\(.id) \(.login)\"")"; then
  read -r id login <<<"$user"
  git config --global user.name "$login"
  git config --global user.email "$id+$login@users.noreply.github.com"
  echo "git-setup: git uses the gh login, commits as $login"
fi
exit 0
