# Dépannage

## `fuck` : commande introuvable après installation

**Cause probable** : `~/.local/bin` (où `pipx` installe les binaires) n'est
pas sur le `PATH`, ou l'alias n'a pas été rechargé.

1. `pipx ensurepath` puis ouvrez un nouveau terminal.
2. Vérifiez que l'alias est bien dans votre `.bashrc`/`.zshrc` :
   `grep thefuck ~/.bashrc`
3. S'il manque : `eval "$(thefuck --alias)" >> ~/.bashrc` puis
   `source ~/.bashrc`.
4. `command -v thefuck` doit renvoyer un chemin. Sinon, `pipx list` pour
   vérifier que l'installation a réussi.

## "Aucune commande fournie" alors que je viens de taper `fuck`

**Cause** : `fuck` est invoqué directement sans passer par l'alias shell
(donc sans argument), ou l'alias n'a pas été activé dans le shell courant.

1. Vérifiez l'alias : `type fuck` doit afficher la fonction générée par
   `--alias`, pas "command not found".
2. Si vous avez modifié `.bashrc` dans cette session, `source ~/.bashrc`.

## "Aucune correction trouvée"

Cas normal si aucune règle ne reconnaît l'erreur. Pistes :

1. `fuck --debug` : affiche les exceptions internes des règles au lieu de
   les ignorer silencieusement (utile si une règle plante au lieu de ne
   pas matcher).
2. Si la commande est dans `DEFAULT_DANGEROUS_PATTERNS` (voir
   `docs/ARCHITECTURE.md`), elle n'a pas été réexécutée donc aucune sortie
   n'a pu être capturée — certaines règles qui ont besoin de `stderr` ne se
   déclenchent pas. C'est voulu (sécurité), pas un bug.
3. Vérifiez `fuck --list-rules` : la règle que vous attendez est peut-être
   désactivée via `exclude_rules`.
4. Écrivez votre propre règle (`docs/RULES.md`) si le cas n'est pas couvert.

## `fuck` reste bloqué plusieurs secondes

**Cause** : la commande rejouée est lente (installation, build, requête
réseau). `wait_command` (3 s par défaut) borne ce temps — au-delà, `fuck`
abandonne avec un avertissement `⏱ Délai dépassé` et continue avec la
sortie partielle capturée.

- Pour les commandes légitimement longues, augmentez `wait_command` dans
  `~/.config/thefuck/settings.toml` :
  ```toml
  wait_command = 15
  ```
- Pour une invocation ponctuelle :
  `THEFUCK_WAIT_COMMAND=15 fuck`

## `-r` s'arrête avec "Limite de N tentative(s) atteinte"

Comportement voulu (anti-boucle) : la correction proposée a échoué
`repeat_limit` fois de suite (5 par défaut) sans succès. Corrigez
manuellement, ou augmentez `repeat_limit` si vous savez que la chaîne de
corrections va converger (rare).

## Une commande dangereuse n'a pas été rejouée ("⚠ Commande jugée sensible")

Comportement voulu. `fuck` cherche quand même une correction, mais sans
sortie capturée — certaines règles ne se déclencheront donc pas. Si la
correction attendue a besoin de `stderr`, il faut la trouver/l'exécuter
manuellement.

Pour ajouter vos propres motifs à ne jamais rejouer (ex. un script de
déploiement interne) :

```python
# ~/.config/thefuck/settings.py
extra_dangerous_patterns = [r"\bmon-script-de-prod\b", r"\bterraform\s+apply\b"]
```

## ⚠ Limite de sécurité connue (liste noire, pas liste blanche)

`fuck` rejoue par défaut **toute commande qui n'est pas explicitement
reconnue comme dangereuse** (`DEFAULT_DANGEROUS_PATTERNS` dans
`shell.py`). Cette liste est volontairement non exhaustive pour ne pas
bloquer les corrections légitimes qu'on n'a pas encore pensé à exempter.

**Conséquence** : une commande qui a déjà eu un effet de bord non couvert
par la liste (ex. un script interne, un outil maison, une commande qui
écrit côté serveur sans utiliser une méthode HTTP explicite) sera rejouée
une seconde fois par `fuck`, répétant potentiellement cet effet de bord.

**Mitigation actuelle** : ajoutez vos commandes sensibles à
`extra_dangerous_patterns` (voir ci-dessus).

**Mitigation plus stricte (non activée par défaut)** : un mode liste
blanche — ne rejouer automatiquement que des commandes reconnues comme
sûres (`ls`, `cd`, `git status`, requêtes de lecture des gestionnaires de
paquets...) et demander confirmation avant de rejouer tout le reste — est
envisageable mais ralentirait l'usage courant. Si ce compromis ne convient
pas à votre contexte (environnement de production, scripts internes
sensibles), c'est la piste à implémenter en priorité — voir
`docs/CONTRIBUTING.md`.

## Remonter un problème

Ce projet n'a pas (encore) de dépôt central de suivi des tickets : gardez
une trace locale des cas non couverts (commande, message d'erreur exact,
règle attendue) pour alimenter `docs/RULES.md` et les tests de
non-régression.
