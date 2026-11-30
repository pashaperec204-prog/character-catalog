"""Text-game terminal interface."""
import argparse
from pathlib import Path
import shlex

from .game import TextGame, fighter_from_catalog
from .genshin_api import GenshinApi
from .service import CharacterCatalog
from .storage import JsonCatalogStore


HELP = ("Команди: list, refresh, start <id1> <id2>, attack, ability, heal, guard, "
        "status, history, save [шлях], load [шлях], exit")


class GameCLI:
    def __init__(self, catalog, save_file, input_func=input, output=print):
        self.catalog = catalog
        self.save_file = Path(save_file)
        self.game = TextGame()
        self.input = input_func
        self.output = output

    def execute(self, command):
        parts = shlex.split(command)
        if not parts:
            return True
        cmd, *args = parts
        if cmd in ("exit", "quit"):
            return False
        if cmd == "help":
            self.output(HELP)
        elif cmd == "list":
            if args:
                raise ValueError("Використання: list")
            for entry in self.catalog.list_entries():
                self.output(f'{entry["id"]}: {entry["label"]}')
        elif cmd == "refresh":
            if args:
                raise ValueError("Використання: refresh")
            self.output(f"Отримано персонажів: {self.catalog.refresh()}")
        elif cmd == "start":
            if len(args) != 2:
                raise ValueError("Використання: start <id1> <id2>")
            if args[0].lower() == args[1].lower():
                raise ValueError("Виберіть різних персонажів.")
            first, second = (fighter_from_catalog(self.catalog, x) for x in args)
            self.output(self.game.start(first, second))
        elif cmd in ("attack", "ability", "heal", "guard"):
            if args:
                raise ValueError(f"Використання: {cmd}")
            self.output(self.game.act(cmd))
            self.output(self.game.status())
        elif cmd == "status":
            if args:
                raise ValueError("Використання: status")
            self.output(self.game.status())
        elif cmd == "history":
            if args:
                raise ValueError("Використання: history")
            self.output("\n".join(self.game.state.history) or "Історія порожня.")
        elif cmd in ("save", "load"):
            if len(args) > 1:
                raise ValueError(f"Використання: {cmd} [шлях]")
            path = Path(args[0]) if args else self.save_file
            if cmd == "save":
                self.game.save(path)
                self.output(f"Стан збережено: {path}")
            else:
                self.output(self.game.load(path))
        else:
            raise ValueError("Невідома команда. Уведіть help.")
        return True

    def run(self):
        self.output("Текстова гра. " + HELP)
        while True:
            try:
                line = self.input("game> ")
                if not self.execute(line):
                    break
            except (KeyboardInterrupt, EOFError):
                break
            except (ValueError, OSError, KeyError, TypeError) as error:
                self.output(f"Помилка: {error}")
        self.output("Гру завершено.")


def main():
    parser = argparse.ArgumentParser(description="Покрокова текстова гра")
    parser.add_argument("--data-file", type=Path, default=Path.home() / ".character_catalog" / "catalog.json")
    parser.add_argument("--save-file", type=Path, default=Path.home() / ".character_catalog" / "game_save.json")
    args = parser.parse_args()
    catalog = CharacterCatalog(GenshinApi(), JsonCatalogStore(args.data_file))
    GameCLI(catalog, args.save_file).run()


if __name__ == "__main__":
    main()
