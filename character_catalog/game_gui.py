"""PySide6 game window with turn history and save/load actions."""
from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QHBoxLayout, QLabel, QMainWindow,
    QMessageBox, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget,
)

from .game import TextGame, fighter_from_catalog


class GameWindow(QMainWindow):
    def __init__(self, catalog, save_file=None):
        super().__init__()
        self.catalog = catalog
        self.game = TextGame()
        self.save_file = Path(save_file or catalog.store.path.parent / "game_save.json")
        self.setWindowTitle("Текстова гра: бій персонажів")
        self.resize(800, 660)
        self.setMinimumSize(590, 480)
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #141d2a; color: #f3eee2; font-size: 14px; }
            QPlainTextEdit, QComboBox { background: #202c3c; color: #f4f0e6; padding: 7px;
                border: 1px solid #53647b; border-radius: 5px; }
            QPushButton { background: #33455c; color: #ffffff; padding: 8px;
                border: 1px solid #60718b; border-radius: 6px; }
            QPushButton:hover { background: #526782; }
        """)
        main = QWidget()
        self.setCentralWidget(main)
        layout = QVBoxLayout(main)
        title = QLabel("Покрокова текстова гра")
        title.setStyleSheet("font-size: 24px; font-weight: bold; color: #f1d6a9;")
        layout.addWidget(title)
        selectors = QHBoxLayout()
        self.first = QComboBox()
        self.second = QComboBox()
        selectors.addWidget(QLabel("Гравець 1:"))
        selectors.addWidget(self.first, 1)
        selectors.addWidget(QLabel("Гравець 2:"))
        selectors.addWidget(self.second, 1)
        layout.addLayout(selectors)
        first_row = QHBoxLayout()
        for name, handler in (("Оновити список", self.refresh_entries), ("Почати бій", self.start_game)):
            button = QPushButton(name)
            button.clicked.connect(handler)
            first_row.addWidget(button)
        layout.addLayout(first_row)
        self.status = QLabel("Виберіть двох персонажів та почніть гру.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setPlaceholderText("Історія ходів з’явиться тут.")
        layout.addWidget(self.log, 1)
        actions = QHBoxLayout()
        for name, action in (("Атака", "attack"), ("Здібність", "ability"),
                             ("Лікування", "heal"), ("Захист", "guard")):
            button = QPushButton(name)
            button.clicked.connect(lambda _=False, a=action: self.make_move(a))
            actions.addWidget(button)
        layout.addLayout(actions)
        saves = QHBoxLayout()
        for name, handler in (("Зберегти", self.save_game), ("Завантажити", self.load_game),
                              ("Історія", self.show_history)):
            button = QPushButton(name)
            button.clicked.connect(handler)
            saves.addWidget(button)
        layout.addLayout(saves)
        self.refresh_entries()

    def report_error(self, error):
        QMessageBox.warning(self, "Текстова гра", str(error))

    def refresh_entries(self):
        try:
            entries = self.catalog.list_entries()
            self.first.clear()
            self.second.clear()
            for entry in entries:
                label = f'{entry["label"]} ({entry["id"]})'
                self.first.addItem(label, entry["id"])
                self.second.addItem(label, entry["id"])
            if self.second.count() > 1:
                self.second.setCurrentIndex(1)
            self.status.setText(
                f"Доступно персонажів: {len(entries)}. Для оновлення API використовуйте каталог."
            )
        except (ValueError, OSError, KeyError) as error:
            self.report_error(error)

    def start_game(self):
        try:
            a, b = self.first.currentData(), self.second.currentData()
            if not a or not b or a == b:
                raise ValueError("Виберіть двох різних персонажів із каталогу.")
            self.game.start(fighter_from_catalog(self.catalog, a), fighter_from_catalog(self.catalog, b))
            self.show_history()
        except (ValueError, OSError, KeyError) as error:
            self.report_error(error)

    def make_move(self, action):
        try:
            self.game.act(action)
            self.show_history()
        except ValueError as error:
            self.report_error(error)

    def show_history(self):
        self.log.setPlainText("\n".join(self.game.state.history))
        self.status.setText(self.game.status())
        bar = self.log.verticalScrollBar()
        bar.setValue(bar.maximum())

    def save_game(self):
        file, _ = QFileDialog.getSaveFileName(self, "Зберегти гру", str(self.save_file), "JSON (*.json)")
        if not file:
            return
        try:
            self.game.save(file)
            self.save_file = Path(file)
            self.status.setText(f"Гру збережено: {file}")
        except (ValueError, OSError) as error:
            self.report_error(error)

    def load_game(self):
        file, _ = QFileDialog.getOpenFileName(self, "Завантажити гру", str(self.save_file.parent), "JSON (*.json)")
        if not file:
            return
        try:
            self.game.load(file)
            self.save_file = Path(file)
            self.show_history()
        except (ValueError, OSError, KeyError, TypeError) as error:
            self.report_error(error)


def main():
    import argparse
    import sys
    from PySide6.QtWidgets import QApplication
    from .genshin_api import GenshinApi
    from .service import CharacterCatalog
    from .storage import JsonCatalogStore
    parser = argparse.ArgumentParser(description="Графічна текстова гра")
    parser.add_argument("--data-file", type=Path, default=Path.home() / ".character_catalog" / "catalog.json")
    parser.add_argument("--save-file", type=Path, default=Path.home() / ".character_catalog" / "game_save.json")
    args = parser.parse_args()
    app = QApplication(sys.argv[:1])
    try:
        catalog = CharacterCatalog(GenshinApi(), JsonCatalogStore(args.data_file))
    except (OSError, ValueError) as error:
        QMessageBox.critical(None, "Текстова гра", str(error))
        return 1
    window = GameWindow(catalog, args.save_file)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
