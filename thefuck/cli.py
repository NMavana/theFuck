"""Point d'entrée en ligne de commande."""
import sys

import click

from . import config as config_module
from . import history as history_module
from .corrector import Correction, get_corrections
from .rules import get_all_rules
from .shell import Command, get_alias_script, is_dangerous, run_command
from .ui import (
    make_console, show_failed_command, show_history, show_rules, show_stats,
    select_correction,
)


def _rank_by_usage(corrections, usage_counts):
    """Fait remonter en tête les corrections dont la règle a déjà été choisie
    le plus souvent par l'utilisateur (petit apprentissage local). Le tri est
    stable : à usage égal, l'ordre de priorité des règles est conservé."""
    return sorted(corrections, key=lambda c: -usage_counts.get(c.rule_name, 0))


def _probe_command(script, settings, console):
    """Exécute (ou pas) la commande pour obtenir son Command avec sortie
    capturée. Les commandes jugées dangereuses ne sont jamais rejouées : on
    continue quand même la recherche de correction, mais sans sortie (donc
    certaines règles ne se déclencheront pas - c'est le compromis de
    sécurité voulu). Retourne (command, should_continue)."""
    if is_dangerous(script, settings.get("extra_dangerous_patterns")):
        console.print(
            f"[bold yellow]⚠ Commande jugée sensible, non réexécutée automatiquement :[/bold yellow] {script}"
        )
        return Command(script=script, stdout="", stderr=""), True

    timeout = settings.get("wait_command") or None
    returncode, stdout, stderr = run_command(script, timeout=timeout)

    if returncode is None:
        console.print(
            f"[bold yellow]⏱ Délai dépassé ({timeout}s, voir wait_command) : "
            "sortie partielle utilisée.[/bold yellow]"
        )
        return Command(script=script, stdout=stdout, stderr=stderr), True

    if returncode == 0:
        return Command(script=script, stdout=stdout, stderr=stderr), False

    return Command(script=script, stdout=stdout, stderr=stderr), True


def _auto_chain_correction(correction, settings, console, usage_counts):
    """Pousse une correction plus loin tant que la commande corrigée échoue
    elle-même pour une raison que nos règles savent corriger. C'est ce qui
    évite le problème "il corrige sudo mais pas update" : au lieu de
    s'arrêter au premier correctif trouvé, on sonde la commande corrigée et,
    si elle échoue encore pour une cause connue, on fusionne le correctif
    suivant directement dans la suggestion - avant même de l'afficher.
    Borné par auto_chain_depth, et protégé par les mêmes garde-fous que -r
    (jamais sur une commande dangereuse, timeout via wait_command)."""
    if not settings.get("auto_chain", True):
        return correction

    chain_names = [correction.rule_name]
    current = correction
    depth = max(0, int(settings.get("auto_chain_depth") or 0))

    for _ in range(depth):
        probe_command, still_failing = _probe_command(current.new_command, settings, console)
        if not still_failing:
            break
        next_corrections = get_corrections(probe_command, settings)
        if not next_corrections:
            break
        next_corrections = _rank_by_usage(next_corrections, usage_counts)
        best = next_corrections[0]
        if best.new_command.strip() == current.new_command.strip():
            break
        chain_names.append(best.rule_name)
        current = Correction(rule_name="+".join(chain_names), new_command=best.new_command)

    return current


def _dedupe_corrections(corrections):
    """Un chaînage peut faire converger deux candidats différents vers la
    même commande finale : on garde le premier (le mieux classé)."""
    seen = set()
    result = []
    for correction in corrections:
        if correction.new_command not in seen:
            seen.add(correction.new_command)
            result.append(correction)
    return result


@click.command(context_settings={"ignore_unknown_options": True})
@click.argument("command_parts", nargs=-1, type=click.UNPROCESSED)
@click.option("-y", "--yeah", "--hard", "yeah", is_flag=True,
              help="Exécute la correction sans demander de confirmation.")
@click.option("-r", "--repeat", "repeat", is_flag=True,
              help="Si la correction échoue aussi, repropose une correction "
                   "(jusqu'à repeat_limit tentatives).")
@click.option("--alias", "want_alias", is_flag=True,
              help="Affiche le script d'alias à ajouter à .bashrc/.zshrc/config.fish.")
@click.option("--alias-name", default="fuck", show_default=True,
              help="Nom de l'alias shell à générer.")
@click.option("--shell", "shell_name", default="bash", show_default=True,
              type=click.Choice(["bash", "zsh", "fish"]))
@click.option("--no-color", is_flag=True, help="Désactive les couleurs.")
@click.option("--debug", is_flag=True, help="Affiche les erreurs internes des règles.")
@click.option("--history", "history_count", is_flag=False, flag_value=10, default=None,
              type=int, metavar="[N]",
              help="Affiche les N dernières corrections appliquées (défaut 10).")
@click.option("--stats", "show_stats_flag", is_flag=True,
              help="Affiche les règles les plus utilisées.")
@click.option("--list-rules", "list_rules_flag", is_flag=True,
              help="Liste les règles actives et leur priorité.")
@click.option("--no-chain", "no_chain", is_flag=True,
              help="Désactive le chaînage automatique des corrections en cascade.")
def main(command_parts, yeah, repeat, want_alias, alias_name, shell_name, no_color, debug,
         history_count, show_stats_flag, list_rules_flag, no_chain):
    """Corrige la dernière commande shell qui a échoué.

    Usage typique : via l'alias shell généré par --alias (par défaut `fuck`),
    qui appelle automatiquement le binaire `thefuck` sur la dernière commande.
    """
    settings = config_module.load_settings()
    if debug:
        settings["debug"] = True
    if yeah:
        settings["require_confirmation"] = False
    if no_color:
        settings["no_color"] = True
    if no_chain:
        settings["auto_chain"] = False

    console = make_console(settings)

    if want_alias:
        click.echo(get_alias_script(shell_name, alias_name))
        return

    if history_count is not None:
        show_history(console, history_module.recent(history_count))
        return

    if show_stats_flag:
        show_stats(console, history_module.rule_usage_counts())
        return

    if list_rules_flag:
        show_rules(console, get_all_rules(settings))
        return

    script = " ".join(command_parts).strip()

    if not script:
        console.print("[bold red]Aucune commande fournie.[/bold red] "
                       "Installez d'abord l'alias avec --alias.")
        sys.exit(1)

    command, failed = _probe_command(script, settings, console)
    if not failed:
        # La commande a en fait réussi cette fois : rien à faire.
        sys.exit(0)

    show_failed_command(console, command)
    usage = history_module.rule_usage_counts()
    corrections = get_corrections(command, settings)
    corrections = _rank_by_usage(corrections, usage)

    # On borne aux candidats qui seront effectivement affichés avant de les
    # chaîner, pour ne pas sonder (ré-exécuter) des suggestions masquées.
    max_suggestions = settings.get("max_suggestions") or len(corrections)
    corrections = corrections[:max_suggestions]
    corrections = [_auto_chain_correction(c, settings, console, usage) for c in corrections]
    corrections = _dedupe_corrections(corrections)

    chosen = select_correction(corrections, settings, original_script=script)

    if chosen is None:
        sys.exit(1)

    history_module.record(script, chosen.new_command, chosen.rule_name)

    # La commande corrigée est imprimée sur stdout : c'est elle que
    # la fonction shell (alias) va 'eval'.
    click.echo(chosen.new_command)

    if repeat:
        current = chosen
        max_attempts = max(1, int(settings.get("repeat_limit") or 5))
        for attempt in range(max_attempts):
            next_command, still_failing = _probe_command(current.new_command, settings, console)
            if not still_failing:
                break
            next_corrections = get_corrections(next_command, settings)
            next_corrections = _rank_by_usage(next_corrections, history_module.rule_usage_counts())
            next_chosen = select_correction(next_corrections, settings, original_script=current.new_command)
            if next_chosen is None:
                break
            history_module.record(current.new_command, next_chosen.new_command, next_chosen.rule_name)
            click.echo(next_chosen.new_command)
            current = next_chosen
        else:
            console.print(
                f"[yellow]⚠ Limite de {max_attempts} tentative(s) atteinte (-r / repeat_limit).[/yellow]"
            )


if __name__ == "__main__":
    main()
