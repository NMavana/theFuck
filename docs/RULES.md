# Référence des règles

Chaque règle est un module de `thefuck/rules/` exposant :

- `match(command) -> bool` — doit-elle s'appliquer à cette commande échouée ?
- `get_new_command(command) -> str | list[str] | None` — la correction proposée.
- `priority` *(optionnel, défaut 1000)* — plus petit = essayé avant les autres.

`command` a trois attributs : `command.script` (texte brut), `command.stdout`,
`command.stderr` (capturés en rejouant la commande), et la propriété
`command.script_parts` (découpage `shlex`).

La liste à jour, avec les priorités effectives, s'obtient avec :

```bash
fuck --list-rules
```

## Règles, par priorité croissante

| Priorité | Règle | Déclencheur | Correction |
|---:|---|---|---|
| 50 | `no_command_apt_hint` | bash/`command-not-found` suggère déjà un nom (`did you mean: sudo`) | Utilise directement la suggestion native (plus fiable que deviner via `$PATH`) |
| 100 | `sudo` | "Permission denied" / "Operation not permitted" | Préfixe la commande par `sudo` |
| 200 | `ssh_host_key_changed` | SSH refuse une connexion ("REMOTE HOST IDENTIFICATION HAS CHANGED") | Supprime la ligne obsolète de `known_hosts` (via `sed`), puis relance |
| 300 | `pip_module_not_found` | `ModuleNotFoundError` / `ImportError` | `pip install <module> && <commande>` |
| 350 | `apt_invalid_operation` | `apt`/`apt-get` : "Invalid operation" | Corrige la sous-commande par comparaison avec la liste réelle (`update`, `install`, `remove`...) |
| 400 | `apt_no_package` | `apt install` : "Unable to locate package" | `sudo apt-get update && <commande>` |
| 400 | `pkg_manager_refresh` | `dnf`/`yum`/`pacman`/`zypper`/`apk`/`xbps-install` : paquet introuvable | Rafraîchit l'index du gestionnaire concerné avant de réessayer |
| 850 | `cd_correction` | `cd` : "No such file or directory" | Corrige une faute de frappe dans le nom de dossier (comparaison avec les dossiers du parent) |
| 900 | `cd_mkdir` | `cd` : dossier inexistant (si `cd_correction` n'a pas trouvé de faute de frappe) | `mkdir -p <dossier> && cd <dossier>` |
| 1000 | `cd_parent` | `cd..` | `cd ..` |
| 1000 | `chmod_x` | `./script.sh` : "Permission denied" | `chmod +x script.sh && ./script.sh` |
| 1000 | `dirty_unzip` | `unzip archive.zip` sans `-d` | `unzip archive.zip -d archive` (évite d'étaler les fichiers) |
| 1000 | `docker_not_running` | `docker` : "Cannot connect to the Docker daemon" | `sudo systemctl start docker && <commande>` |
| 1000 | `git_branch_typo` | `git brnch` : "is not a git command" | Corrige la sous-commande git par comparaison avec la liste connue |
| 1000 | `git_push` | `git push` : pas de branche amont | Ajoute `--set-upstream origin <branche>` |
| 1000 | `mkdir_p` | `mkdir a/b/c` : parent inexistant | Ajoute `-p` |
| 1000 | `npm_missing_script` | `npm run biuld` : "missing script" | Corrige par comparaison avec les scripts déclarés dans `package.json` |
| 1000 | `sl_ls` | `sl` (faute de frappe classique) | `ls` |
| 1000 | `tar_wrong_compression` | `tar` : "not in gzip format" etc. | Retire l'option de compression erronée (`-z`/`-j`/`-J`), laisse `tar` détecter le format |
| 9999 | `no_command` | Commande introuvable, sans indice natif disponible | Cherche l'exécutable le plus proche dans `$PATH` (`difflib`) |

## Exemple : avant / après

```
$ sudi apt updates
Command 'sudi' not found, did you mean: sudo
$ fuck
✗ sudi apt updates
✔ sudo apt update    [no_command_apt_hint+apt_invalid_operation]
```

(Voir `docs/ARCHITECTURE.md` — section "Chaînage automatique" — pour
comprendre le `+` dans le nom de règle affiché.)

## Écrire sa propre règle

Déposez un fichier dans `~/.config/thefuck/rules/ma_regle.py` :

```python
def match(command):
    return "monerreur" in (command.stderr or "")

def get_new_command(command):
    return command.script.replace("mauvaise", "bonne")

priority = 500  # optionnel
```

Rechargée automatiquement à chaque invocation de `fuck` — aucune
réinstallation nécessaire. Voir `docs/CONTRIBUTING.md` pour ajouter une
règle directement au projet (tests inclus).
