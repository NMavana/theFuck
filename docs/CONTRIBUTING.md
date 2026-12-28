# Contribuer au projet

## Mise en place de l'environnement

```bash
git clone <ce dépôt>
cd thefuck
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

La suite de tests doit passer avant toute modification.

## Organisation du dépôt

```
thefuck/
├── thefuck/
│   ├── cli.py          # point d'entrée, orchestration
│   ├── shell.py         # Command, run_command, is_dangerous, alias shell
│   ├── config.py        # chargement settings.toml / settings.py / env
│   ├── corrector.py      # applique les règles à une Command
│   ├── history.py        # journal + stats d'usage
│   ├── ui.py             # affichage rich, sélection interactive
│   └── rules/            # une règle = un fichier (voir docs/RULES.md)
├── tests/
├── docs/                 # cette documentation
└── .github/workflows/    # CI (Python 3.9 à 3.15 et plusieurs distributions Linux)
```

Voir `docs/ARCHITECTURE.md` pour le rôle de chaque module et les décisions
de conception (sécurité, chaînage, apprentissage).

## Ajouter une règle

1. Créez `thefuck/rules/ma_regle.py` avec `match(command)` et
   `get_new_command(command)` (voir le format détaillé dans
   `docs/RULES.md`).
2. Donnez-lui une `priority` cohérente avec le tableau de `docs/RULES.md` :
   plus la correction est fiable/spécifique, plus la priorité doit être
   basse (essayée tôt) ; les corrections "au jugé" (comme `no_command`)
   restent en dernier recours (9999).
3. Ajoutez un test dans `tests/test_rules.py` : construisez un
   `Command(script=..., stderr=...)` reproduisant le message d'erreur réel
   (testez la vraie commande dans un terminal pour capturer le message
   exact plutôt que de le deviner).
4. `pytest -q` — tout doit passer.
5. Mettez à jour le tableau dans `docs/RULES.md`.

## Ajouter un réglage de configuration

1. Ajoutez une entrée dans `DEFAULTS` (`thefuck/config.py`).
2. Si le réglage doit être override-able par variable d'environnement,
   ajoutez-la dans `env_map` de `_load_env_overrides`, avec la conversion
   de type adaptée.
3. Documentez-la dans la section Configuration du `README.md`.
4. Testez son chargement dans `tests/test_config.py`.

## Modifier le chaînage automatique ou la boucle `-r`

Ce sont les parties les plus délicates (`cli.py`) : elles exécutent des
commandes de manière quasi automatique. Toute modification doit continuer à
respecter, sans exception :

- `is_dangerous()` avant toute réexécution (`shell.py`) ;
- un `timeout` (`wait_command`) sur chaque appel à `run_command` ;
- une borne explicite sur le nombre d'itérations (`auto_chain_depth`,
  `repeat_limit`) — jamais de boucle `while True` sans compteur.

Voir `docs/TROUBLESHOOTING.md` pour les limites connues de ce modèle de
sécurité (liste noire, pas liste blanche).

## Tests

```bash
pytest -q                     # tous les tests
pytest tests/test_rules.py    # une règle en particulier
pytest -k apt                 # tests dont le nom contient "apt"
```

La CI (`.github/workflows/tests.yml`) relance la suite sur Python 3.9 à 3.15
et la dernière version stable de Python 3 sur Ubuntu 24.04, puis sur le Python
système d'Ubuntu, Debian, Fedora et Alpine. Un correctif qui ne fonctionne que
sur une version ou une distribution ne sera pas détecté localement si vous
n'en testez qu'une.

## Style

- Docstrings et commentaires en français (cohérence avec l'existant).
- Pas de dépendance ajoutée sans raison forte : le projet cible
  explicitement une installation légère (`click`, `rich`, `readchar`,
  `tomli` sur Python < 3.11).
- Toute commande exécutée automatiquement (sans confirmation explicite de
  l'utilisateur) doit passer par `shell.run_command` avec un `timeout`, et
  par `is_dangerous` si elle n'a pas encore été approuvée par l'utilisateur.
