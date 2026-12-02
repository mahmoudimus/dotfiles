# dotfiles (stow-migration)

Stow-managed dotfiles. This branch replaces the old Ansible + Mackup setup
on `master`/`pre-ansible` with plain [GNU Stow](https://www.gnu.org/software/stow/)
packages — no playbooks, no Dropbox-synced secrets, just symlinks.

## Bootstrap a new machine

```bash
curl -fsSL https://raw.githubusercontent.com/mahmoudimus/dotfiles/stow-migration/bootstrap | sh -s mac
```

Or, if you've already cloned it:

```bash
git clone -b stow-migration git@github.com:mahmoudimus/dotfiles.git ~/src/dotfiles
~/src/dotfiles/bootstrap mac
```

`bootstrap` installs Homebrew (if missing), installs `git`/`stow`, clones/updates
this repo into `~/src/dotfiles`, then hands off to `install`, which stows each
package with `stow -R`. Pass `mac` or `server` to pick the package set for
that machine (see `MAC_PACKAGES`/`SERVER_PACKAGES` in `install`).

On `mac`, the last step (after `bin/update` has run the Brewfile) clones the
private `verygood-ops/dev-tools` repo to `~/src/dev-tools` and runs its
interactive `bin/dev-tools-install`. It needs GitHub SSH access; if that is
missing the step warns and is skipped, and can be redone by re-running
`bootstrap mac` or running `python3 ~/src/dev-tools/bin/dev-tools-install`.

## Packages

| Package | Contents |
|---|---|
| `main`  | git/ssh/shell env config, `~/.config/*` (starship, ghostty, k9s, bat, atuin, …), `~/bin` scripts |
| `macos` | macOS-only config: `~/Library/Preferences/nsmb.conf` (SMB client) |
| `zsh`   | `.zshrc`, `.zprofile`, `.zsh/*.zsh` fragments, zinit-managed plugins |
| `bash`  | bash equivalents, for `server` hosts without zsh |
| `linux` | Linux/Omarchy SSH client config and `authorized_keys` (stowed after `main` so it wins) |
| `node`  | nodenv + pnpm setup |
| `python`| pyenv setup |
| `rust`  | rustup setup |
| `tmux`  | tmux config + Catppuccin theme loader |
| `screen`| GNU screen config |
| `ai`    | `~/.claude` — agents and skills for Claude Code |

## Tests

```bash
./tests/test.sh
```

The Python test stows the `linux` package into a temporary `$HOME`, checks
the SSH symlinks and config, rejects tracked private keys, and syntax-checks
the shell entry points. GitHub Actions runs it on every push and pull request.

## Ansible vs Stow

Stow manages dotfiles only. Ansible is for system provisioning (packages,
`sshd`, firewall rules, services). Keep them separate; a thin bootstrap script
can call Ansible first and then `./install server`.

## Requirements

- [Homebrew](https://brew.sh) (bootstrap installs it)
- [GNU Stow](https://www.gnu.org/software/stow/) (bootstrap installs it)
- An SSH key registered with GitHub — `zinit`, `nodenv`, `pyenv`, and the
  tmux Catppuccin theme all self-install on first shell load via
  `git clone git@github.com:...`, which needs a working key
  (`.ssh/config` already points `IdentityAgent` at the 1Password SSH agent)
- `brew bundle --file=Brewfile` installs the rest of the toolchain; `bin/update`
  runs it plus the various `update-*` helpers

## Notes

- Adding a new dotfile: drop it in the right package (matching its path
  under `$HOME`) and re-run `stow -R <package>`.
- Adding a new package: create the directory, add it to `MAC_PACKAGES`
  and/or `SERVER_PACKAGES` in `install`.
- The `macos` package relies on `~/Library/Preferences` already existing,
  which it does on any real macOS account. If it were missing, stow would
  fold the whole directory into a symlink rather than linking the one file.
- `stow` refuses to touch a package if any of its target paths already
  exist as real (non-symlink) files — back up and remove the conflicting
  file first, then re-run `stow -R`.
