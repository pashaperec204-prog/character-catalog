import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
from types import SimpleNamespace

from character_catalog.game import Fighter, TextGame, fighter_from_catalog
from character_catalog.game_cli import GameCLI


class GameTests(unittest.TestCase):
    def setUp(self):
        self.game = TextGame()
        self.a = Fighter("a", "Аня", max_hp=80, hp=80, attack=20, defense=4, magic=12)
        self.b = Fighter("b", "Богдан", max_hp=90, hp=90, attack=18, defense=5, magic=10)
        self.game.start(self.a, self.b)

    def test_attack_turn_and_history(self):
        self.game.act("attack")
        self.assertEqual(self.game.state.fighters[1].hp, 90 - (20 + 12 - 5))
        self.assertEqual(self.game.state.active, 1)
        self.assertEqual(len(self.game.state.history), 2)

    def test_guard_halves_next_damage(self):
        self.game.act("guard")
        self.game.act("attack")
        self.assertEqual(self.game.state.fighters[0].hp, 80 - ((18 + 12 - 4 + 1) // 2))
        self.assertFalse(self.game.state.fighters[0].guarding)

    def test_heal_is_capped_and_costs_mana(self):
        self.game.act("heal")
        self.assertEqual(self.game.state.fighters[0].hp, 80)
        self.assertEqual(self.game.state.fighters[0].mana, 22)

    def test_ability_consumes_mana(self):
        self.game.act("ability")
        self.assertEqual(self.game.state.fighters[0].mana, 20)
        self.assertEqual(self.game.state.fighters[1].hp, 90 - (12 + 20 - 5))

    def test_low_mana_does_not_advance_turn(self):
        self.game.state.fighters[0].mana = 0
        with self.assertRaises(ValueError):
            self.game.act("ability")
        self.assertEqual(self.game.state.active, 0)

    def test_winner_and_no_further_moves(self):
        self.game.state.fighters[1].hp = 1
        self.game.act("attack")
        self.assertEqual(self.game.state.winner, "Аня")
        with self.assertRaises(ValueError):
            self.game.act("guard")

    def test_save_load_continues(self):
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / "saves" / "game.json"
            self.game.act("attack")
            self.game.save(file)
            restored = TextGame()
            restored.load(file)
            self.assertEqual(restored.to_dict(), self.game.to_dict())
            restored.act("heal")
            self.assertEqual(restored.state.turn, 3)

    def test_corrupted_save_keeps_old_state(self):
        original = self.game.to_dict()
        with self.assertRaises(ValueError):
            self.game.from_dict({"version": 1, "state": {"fighters": []}})
        self.assertEqual(self.game.to_dict(), original)

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            self.game.start(self.a, self.a)

    def test_catalog_card_integration(self):
        card = SimpleNamespace(id="user:test", name="Test", rarity=5)
        catalog = Mock()
        catalog.show.return_value = (card, True)
        result = fighter_from_catalog(catalog, "USER:TEST")
        self.assertEqual(result.max_hp, 130)
        catalog.show.assert_called_once_with("user:test")

    def test_cli_scenario(self):
        with tempfile.TemporaryDirectory() as d:
            catalog = Mock()
            catalog.show.side_effect = lambda c: (SimpleNamespace(id=c, name=c, rarity=4), True)
            output = []
            cli = GameCLI(catalog, Path(d) / "game.json", output=output.append)
            cli.execute("start amber lisa")
            cli.execute("attack")
            cli.execute("save")
            cli.execute("load")
            cli.execute("history")
            self.assertTrue(any("збережено" in line for line in output))
            self.assertEqual(cli.game.state.turn, 2)


if __name__ == "__main__":
    unittest.main()
