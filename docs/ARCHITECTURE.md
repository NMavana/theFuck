# Architecture

## Contexte et objectifs

`thefuck` corrige la dernière commande shell qui a échoué. C'est un clone
moderne de [nvbn/thefuck](https://github.com/nvbn/thefuck), réécrit pour :

- fonctionner sous Python 3.9+ sans dépendre de `distutils` ;
- fonctionner sur différentes distributions Linux, en préférant bash et en
  utilisant sh comme repli quand bash n'est pas installé (les messages d'erreur
  peuvent alors varier et certaines règles spécifiques ne pas correspondre) ;
- ajouter une couche de sécurité (commandes non réexécutées automatiquement,
  timeout, anti-boucle) absente de l'original ;
- fusionner automatiquement les corrections en cascade au lieu de s'arrêter
  à la première erreur trouvée ;
- apprendre localement des choix de l'utilisateur.

## Vue d'ensemble

```
alias shell "fuck"  →  binaire `thefuck`  →  rejoue la commande échouée
                                           →  trouve les règles qui matchent
                                           →  chaîne les corrections si besoin
                                           →  affiche un choix interactif
                                           →  imprime la commande choisie
                                              sur stdout (eval'd par l'alias)
```

## Modules

| Module | Rôle |
|---|---|
| `shell.py` | Représentation d'une `Command` (script/stdout/stderr), exécution sécurisée (`run_command` avec timeout), détection des commandes dangereuses (`is_dangerous`), génération des scripts d'alias bash/zsh/fish. |
| `config.py` | Chargement de la configuration, par priorité croissante : `settings.toml` → `settings.py` → variables d'environnement `THEFUCK_*`. |
| `rules/` | Un module par règle, chacun exposant `match(command) -> bool` et `get_new_command(command) -> str \| list[str] \| None`, plus un attribut optionnel `priority` (plus petit = essayé en premier). `rules/__init__.py` découvre les règles internes et celles de l'utilisateur (`~/.config/thefuck/rules/*.py`). |
| `corrector.py` | `get_corrections(command, settings)` : applique toutes les règles actives à une `Command`, déduplique, retourne une liste de `Correction(rule_name, new_command)`. |
| `history.py` | Journal des corrections appliquées (`~/.config/thefuck/history.json`) et comptage d'utilisation par règle — sert à la fois à `--history`/`--stats` et au tri adaptatif. |
| `ui.py` | Affichage coloré (`rich`) : diff mot-à-mot, sélection interactive (flèches/Entrée/Ctrl+C), tableaux pour `--history`/`--stats`/`--list-rules`. |
| `cli.py` | Point d'entrée (`click`). Orchestre probe → corrections → chaînage → sélection → impression → boucle `-r`. |

## Décisions clés et compromis

### Rejouer la commande pour capturer sa sortie

Comme l'original `thefuck`, on ne peut savoir pourquoi une commande a échoué
qu'en la rejouant (le shell ne transmet pas stdout/stderr de l'historique).
**Compromis assumé** : une commande jugée dangereuse (`DEFAULT_DANGEROUS_PATTERNS`
dans `shell.py` — `rm -rf`, `git push --force`, `dd`, `shutdown`, requêtes
HTTP qui écrivent, etc.) n'est **jamais** rejouée automatiquement. C'est une
liste noire, pas blanche : elle couvre les cas connus les plus risqués mais
n'est pas exhaustive — voir `docs/TROUBLESHOOTING.md` pour les limites.

### Chaînage automatique (`auto_chain`)

Beaucoup de commandes ont plusieurs fautes à la fois (ex. `sudi apt
updates` : la commande *et* la sous-commande sont fausses). Plutôt que de
corriger une seule faute et forcer l'utilisateur à relancer `fuck`, chaque
suggestion est sondée (rejouée) avant affichage : si elle échouerait
elle-même pour une cause que nos règles savent corriger, la correction
suivante est fusionnée dans la première. Borné par `auto_chain_depth` (2 par
défaut) pour éviter un sondage illimité. Même garde-fous que `-r` (jamais
sur une commande dangereuse, timeout `wait_command`).

### Apprentissage local (historique)

Quand plusieurs règles proposent une correction différente pour la même
erreur, celle que l'utilisateur a le plus souvent choisie par le passé
(`history.rule_usage_counts()`) remonte en tête — tri stable, donc à égalité
d'usage l'ordre de priorité des règles prévaut. Toutes les données restent
locales (`~/.config/thefuck/history.json`), rien n'est transmis.

### Anti-blocage et anti-boucle

- `wait_command` borne le temps de réexécution d'une commande (évite un
  blocage si elle attend une entrée clavier).
- `repeat_limit` borne le nombre de tentatives de `-r` (évite une boucle
  infinie si la correction proposée échoue toujours de la même façon).

## Flux de données pour une invocation

1. `cli.main` reçoit la commande échouée (texte brut, passé par l'alias shell).
2. `_probe_command` : vérifie `is_dangerous`, sinon rejoue avec `run_command(timeout=wait_command)`.
3. `corrector.get_corrections` : toutes les règles actives sont essayées, triées par priorité.
4. `cli._rank_by_usage` : réordonne selon l'historique d'utilisation.
5. `cli._auto_chain_correction` : pour chaque candidat affiché, sonde et fusionne une 2e (ou 3e) correction si besoin.
6. `ui.select_correction` : affiche, laisse choisir, retourne la `Correction` choisie.
7. `history.record` : journalise le choix.
8. La commande choisie est imprimée sur stdout — c'est elle que la fonction shell de l'alias `eval`.
