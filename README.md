# thefuck

Clone moderne de [`thefuck`](https://github.com/nvbn/thefuck), compatible
Linux et Python 3.9+, sans dépendance à `distutils`, avec affichage coloré via
[`rich`](https://github.com/Textualize/rich).

Ubuntu 24.04 est la plateforme de référence. La CI vérifie aussi Debian stable,
Fedora et Alpine avec leur Python système. Les gestionnaires de paquets couverts
incluent apt, dnf, yum, pacman, zypper, apk et xbps.
La version minimale de Python reste 3.9 : si une distribution fournit une
version plus ancienne par défaut, il faut installer un interpréteur plus récent.
L'exécution préfère bash et se replie sur sh ; les messages d'erreur variant
selon le shell et la distribution, certaines règles peuvent être spécifiques.

## Installation

Sur Ubuntu 24.04 et plus généralement tout système "externally-managed"
(PEP 668), utilisez `pipx` :

```bash
cd thefuck
pipx install .             # ou : pipx install -e . en mode éditable
```

Sinon, dans un venv classique (nécessaire pour lancer les tests) :

```bash
cd thefuck
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## Activer l'alias shell

Ajoutez à votre `.bashrc` / `.zshrc` :

```bash
eval "$(thefuck --alias)"
```

Pour fish, dans `config.fish` :

```fish
thefuck --alias --shell fish | source
```

Alias personnalisé (ex. pour les lundis) :

```bash
eval "$(thefuck --alias --alias-name oups)"
```

Rechargez votre shell (`source ~/.bashrc`) pour que l'alias soit actif.

Le binaire installé par pip s'appelle `thefuck` (c'est lui que l'alias appelle
en coulisses) ; ce que vous tapez dans le terminal, c'est `fuck`.

## Utilisation

```bash
$ apt-get install vim
E: Permission denied
$ fuck
✔ sudo apt-get install vim
```

- `fuck -y` (ou `--yeah`, `--hard`) : exécute la correction sans confirmation.
- `fuck -r` : si la commande corrigée échoue encore, propose une nouvelle
  correction.
- `↑` / `↓` : changer de suggestion, `Entrée` : valider, `Ctrl+C` : annuler.
- `--no-color` ou variable d'environnement `NO_COLOR` : désactive les couleurs.
- `fuck --history [N]` : affiche les N dernières corrections appliquées
  (tableau coloré, défaut 10).
- `fuck --stats` : affiche les règles les plus utilisées.
- `fuck --list-rules` : liste les règles actives et leur priorité.

### Chaînage automatique des corrections (évite les corrections à moitié faites)

Certaines commandes ont **plusieurs fautes en même temps** — ex. `sudi apt
updates` a deux problèmes : `sudi` (faute sur la commande) ET `updates` au
lieu de `update` (faute sur la sous-commande). Sans précaution, `fuck`
corrigerait seulement la 1ʳᵉ faute trouvée (`sudo apt updates`), qui échoue
encore, obligeant à relancer `fuck` une 2e fois.

Pour éviter ça, chaque suggestion est maintenant **sondée** avant d'être
affichée : si la commande corrigée échouerait elle-même pour une raison que
nos règles savent corriger, la correction suivante est fusionnée directement
dans la suggestion (jusqu'à `auto_chain_depth` niveaux, 2 par défaut). Le nom
de règle affiché devient alors `règle1+règle2` pour que ce soit transparent :

```
$ sudi apt updates
Command 'sudi' not found, did you mean: sudo
$ fuck
✗ sudi apt updates
✔ sudo apt update    [no_command_apt_hint+apt_invalid_operation]
```

Désactivable avec `--no-chain` ou `auto_chain = false` dans la config. Cette
cascade respecte les mêmes garde-fous que `-r` : jamais sur une commande
dangereuse, et bornée par `wait_command`.

### Apprentissage local

Chaque correction choisie est enregistrée dans
`~/.config/thefuck/history.json`. Quand plusieurs règles proposent une
correction pour la même erreur, `fuck` fait remonter en premier celle que
vous avez le plus souvent choisie par le passé — rien n'est envoyé où que ce
soit, tout reste local.

### Sécurité : commandes non réexécutées automatiquement

Pour capturer la sortie d'une commande échouée et faire matcher les règles,
`fuck` la **rejoue**. Pour une commande destructive ou non idempotente
(`rm -rf`, `dd`, `git push --force`, `shutdown`, une requête HTTP qui écrit
des données, etc.), la rejouer une 2e fois peut avoir de vraies
conséquences. Ces commandes sont détectées (motifs par défaut dans
`thefuck/shell.py::DEFAULT_DANGEROUS_PATTERNS`) et **ne sont jamais
réexécutées** : `fuck` cherche quand même une correction, mais sans sortie
capturée (donc certaines règles ne se déclencheront pas — c'est le compromis
de sécurité voulu). Ajoutez vos propres motifs via `extra_dangerous_patterns`
(regex) dans la configuration.

### Anti-blocage et anti-boucle

- `wait_command` (3 s par défaut) borne le temps pendant lequel `fuck`
  rejoue une commande pour en capturer la sortie : au-delà, il abandonne au
  lieu de rester bloqué (utile si la commande attend une entrée clavier).
- `-r` retente au plus `repeat_limit` fois (5 par défaut) avant d'abandonner
  avec un avertissement, pour éviter une boucle infinie si la correction
  proposée échoue toujours.

## Configuration

Trois façons de configurer `fuck`, par priorité croissante (la suivante
l'emporte sur la précédente) :

**1. `~/.config/thefuck/settings.toml`** (simple, pas de code exécuté) :

```toml
max_suggestions = 5
repeat_limit = 5
require_confirmation = true
```

**2. `~/.config/thefuck/settings.py`** (plus flexible, logique Python possible) :

```python
priority = {"sudo": 100, "no_command": 9999}
debug = False
require_confirmation = True
extra_dangerous_patterns = [r"\bmon-script-de-prod\b"]
```

**3. Variables d'environnement** (override ponctuel, gagne toujours) :

- `THEFUCK_RULES` – règles activées (liste séparée par `:`)
- `THEFUCK_EXCLUDE_RULES` – règles désactivées
- `THEFUCK_REQUIRE_CONFIRMATION` – `true`/`false`
- `THEFUCK_WAIT_COMMAND` – délai max de réexécution (secondes)
- `THEFUCK_NO_COLOR` – `true`/`false`
- `THEFUCK_MAX_SUGGESTIONS` – nombre max de suggestions affichées
- `THEFUCK_REPEAT_LIMIT` – nombre max de tentatives avec `-r`
- `THEFUCK_AUTO_CHAIN` – `true`/`false`, active/désactive le chaînage automatique
- `THEFUCK_AUTO_CHAIN_DEPTH` – nombre de niveaux de cascade résolus (2 par défaut)

## Écrire sa propre règle

Créez `~/.config/thefuck/rules/ma_regle.py` :

```python
def match(command):
    return "monerreur" in (command.stderr or "")

def get_new_command(command):
    return command.script.replace("mauvaise", "bonne")
```

Chaque règle expose `match(command) -> bool` et
`get_new_command(command) -> str | list[str]`. `command` a trois attributs :
`script`, `stdout`, `stderr`.

## Règles incluses

`sudo`, `cd_parent`, `cd_mkdir`, `cd_correction`, `mkdir_p`, `chmod_x`,
`git_push`, `git_branch_typo`, `no_command`, `no_command_apt_hint` (utilise
le "did you mean" natif de bash/command-not-found sur Ubuntu/Debian, plus
fiable que la recherche dans `$PATH`), `dirty_unzip`, `sl_ls`,
`pip_module_not_found` (suggère `pip install <module>` sur un
`ModuleNotFoundError`), `apt_no_package`, `apt_invalid_operation` (corrige
une sous-commande apt mal orthographiée, ex: `apt updates` → `apt update`)
et `pkg_manager_refresh` (rafraîchit l'index apt/dnf/yum/pacman/zypper, apk et
xbps-install quand un paquet est introuvable), `docker_not_running` (démarre le
service Docker), `ssh_host_key_changed` (nettoie `known_hosts` après un
changement de clé), `npm_missing_script` (corrige une faute de frappe dans un
script `npm`/`yarn` d'après `package.json`), `tar_wrong_compression` (laisse
`tar` détecter le format automatiquement).

`fuck --list-rules` affiche la liste à jour avec les priorités.

## Tests

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

Une CI GitHub Actions (`.github/workflows/tests.yml`) lance la suite sur
Python 3.9 à 3.15 ainsi que sur la dernière version stable de Python 3, sur
Ubuntu 24.04. Elle vérifie aussi le Python système sur Ubuntu, Debian, Fedora
et Alpine à chaque push/PR.

## Documentation

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — modules, décisions de
  conception (sécurité, chaînage automatique, apprentissage local).
- [`docs/RULES.md`](docs/RULES.md) — référence de toutes les règles,
  priorités, format pour en écrire une.
- [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md) — mise en place, ajouter
  une règle ou un réglage, conventions.
- [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md) — dépannage courant
  et limites de sécurité connues.

## Licence

MIT, voir [LICENSE](LICENSE).
