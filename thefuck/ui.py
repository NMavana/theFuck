"""Affichage coloré (rich) et interaction clavier (flèches/Entrée/Ctrl+C)."""
import difflib
import sys

from rich.console import Console
from rich.table import Table
from rich.text import Text

try:
    import readchar
    HAS_READCHAR = True
except ImportError:
    HAS_READCHAR = False


def make_console(settings):
    return Console(no_color=bool(settings.get("no_color")), stderr=True, highlight=False)


def show_failed_command(console, command):
    console.print(Text(f"✗ {command.script}", style="bold red"))


def colored_diff_line(old, new):
    """Construit une ligne rich où les mots ajoutés/changés par rapport à
    l'ancienne commande sont surlignés en vert gras, le reste en gris clair."""
    old_words = old.split()
    new_words = new.split()
    matcher = difflib.SequenceMatcher(None, old_words, new_words)
    text = Text()
    for tag, _, _, j1, j2 in matcher.get_opcodes():
        chunk = " ".join(new_words[j1:j2])
        if not chunk:
            continue
        if tag == "equal":
            text.append(chunk + " ", style="grey74")
        else:
            text.append(chunk + " ", style="bold green")
    return text


def select_correction(corrections, settings, original_script=""):
    """Affiche les corrections proposées. Si require_confirmation est faux,
    prend directement la première. Sinon, permet de naviguer avec ↑/↓,
    valider avec Entrée, annuler avec Ctrl+C. Retourne la Correction choisie
    ou None."""
    console = make_console(settings)

    if not corrections:
        console.print(Text("Aucune correction trouvée.", style="yellow"))
        return None

    max_suggestions = settings.get("max_suggestions") or len(corrections)
    hidden_count = max(0, len(corrections) - max_suggestions)
    corrections = corrections[:max_suggestions]

    if not settings.get("require_confirmation", True):
        chosen = corrections[0]
        console.print(Text("✔ ", style="bold green") + colored_diff_line(original_script, chosen.new_command))
        return chosen

    if not HAS_READCHAR or not sys.stdin.isatty():
        # Pas de terminal interactif (scripts, tests) : on prend la 1ère suggestion
        chosen = corrections[0]
        console.print(Text("✔ ", style="bold green") + colored_diff_line(original_script, chosen.new_command))
        return chosen

    index = 0

    def render():
        for i, corr in enumerate(corrections):
            marker = Text("➜ " if i == index else "  ", style="bold cyan" if i == index else "")
            diff_text = colored_diff_line(original_script, corr.new_command)
            tag = Text(f"  [{corr.rule_name}]", style="grey50")
            console.print(marker + diff_text + tag)
        footer = "[enter: exécuter]  [↑/↓: changer]  [ctrl+c: annuler]"
        if hidden_count:
            footer += f"   (+{hidden_count} autre(s) masquée(s), voir max_suggestions)"
        console.print(Text(footer, style="italic grey50"))

    render()
    while True:
        key = readchar.readkey()
        if key == readchar.key.ENTER:
            return corrections[index]
        elif key == readchar.key.UP:
            index = (index - 1) % len(corrections)
            console.print()
            render()
        elif key == readchar.key.DOWN:
            index = (index + 1) % len(corrections)
            console.print()
            render()
        elif key in (readchar.key.CTRL_C, "\x03"):
            return None


def show_history(console, entries):
    """Affiche les dernières corrections appliquées (fuck --history)."""
    if not entries:
        console.print(Text("Aucun historique pour le moment.", style="yellow"))
        return
    table = Table(title=f"{len(entries)} dernière(s) correction(s)")
    table.add_column("Commande", style="red")
    table.add_column("Correction", style="bold green")
    table.add_column("Règle", style="grey50")
    for entry in entries:
        table.add_row(entry["old"], entry["new"], entry["rule"])
    console.print(table)


def show_stats(console, counts):
    """Affiche les règles les plus utilisées par l'utilisateur (fuck --stats)."""
    if not counts:
        console.print(Text("Aucune statistique pour le moment.", style="yellow"))
        return
    table = Table(title="Règles les plus utilisées")
    table.add_column("Règle", style="cyan")
    table.add_column("Utilisations", style="bold green", justify="right")
    for rule_name, count in sorted(counts.items(), key=lambda kv: -kv[1]):
        table.add_row(rule_name, str(count))
    console.print(table)


def show_rules(console, rules):
    """Affiche la liste des règles actives, triées par priorité (fuck --list-rules)."""
    if not rules:
        console.print(Text("Aucune règle active.", style="yellow"))
        return
    table = Table(title=f"{len(rules)} règle(s) active(s), par priorité")
    table.add_column("Priorité", style="grey50", justify="right")
    table.add_column("Règle", style="cyan")
    for rule in rules:
        table.add_row(str(rule.priority), rule.name)
    console.print(table)
