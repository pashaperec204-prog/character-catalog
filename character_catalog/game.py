"""Deterministic, serializable two-character turn-based combat."""
from dataclasses import asdict, dataclass, field
import json
import os
from pathlib import Path
import tempfile


@dataclass
class Fighter:
    code: str
    name: str
    max_hp: int = 100
    hp: int = 100
    attack: int = 18
    defense: int = 5
    magic: int = 10
    mana: int = 30
    guarding: bool = False

    def __post_init__(self):
        if not self.code or not self.name:
            raise ValueError("У персонажа має бути код та ім’я.")
        for key in ("max_hp", "attack", "defense", "magic"):
            if getattr(self, key) <= 0:
                raise ValueError(f"{key} має бути додатним.")
        if self.hp < 0 or self.hp > self.max_hp or self.mana < 0:
            raise ValueError("Некоректне значення HP або мани.")


@dataclass
class GameState:
    fighters: list[Fighter] = field(default_factory=list)
    active: int = 0
    turn: int = 0
    started: bool = False
    winner: str | None = None
    history: list[str] = field(default_factory=list)


class TextGame:
    def __init__(self):
        self.state = GameState()

    @staticmethod
    def from_card(card):
        rarity = card.rarity if isinstance(card.rarity, int) else 4
        rarity = max(1, min(5, rarity))
        max_hp = 80 + rarity * 10
        return Fighter(code=card.id, name=card.name, max_hp=max_hp, hp=max_hp,
                       attack=12 + rarity * 2, defense=3 + rarity,
                       magic=8 + rarity * 2, mana=30)

    def start(self, first: Fighter, second: Fighter):
        if first.code == second.code:
            raise ValueError("Виберіть двох різних персонажів.")
        self.state = GameState(fighters=[Fighter(**asdict(first)), Fighter(**asdict(second))],
                               active=0, turn=1, started=True,
                               history=[f"Початок бою: {first.name} проти {second.name}."])
        return self.status()

    def status(self):
        s = self.state
        if not s.started:
            return "Гру ще не розпочато."
        result = [f"Хід {s.turn}. " + (f"Переможець: {s.winner}." if s.winner else f"Діє: {s.fighters[s.active].name}.")]
        for f in s.fighters:
            result.append(f'{f.name}: HP {f.hp}/{f.max_hp}, MP {f.mana}, захист {"так" if f.guarding else "ні"}')
        return "\n".join(result)

    def act(self, action: str):
        s = self.state
        if not s.started or s.winner:
            raise ValueError("Спочатку почніть нову гру.")
        actor = s.fighters[s.active]
        opponent = s.fighters[1 - s.active]
        action = action.lower().strip()
        if action not in ("attack", "ability", "heal", "guard"):
            raise ValueError("Дії: attack, ability, heal, guard.")
        if action == "ability" and actor.mana < 10:
            raise ValueError("Недостатньо мани для здібності (10 MP).")
        if action == "heal" and actor.mana < 8:
            raise ValueError("Недостатньо мани для лікування (8 MP).")
        if action in ("attack", "ability"):
            if action == "ability":
                actor.mana -= 10
                raw = actor.magic + 20
                label = "здібністю"
            else:
                raw = actor.attack + 12
                label = "атакою"
            damage = max(1, raw - opponent.defense)
            if opponent.guarding:
                damage = max(1, (damage + 1) // 2)
            opponent.guarding = False
            opponent.hp = max(0, opponent.hp - damage)
            message = f"{actor.name} завдає {damage} шкоди {label} персонажу {opponent.name}."
        elif action == "heal":
            actor.mana -= 8
            restored = min(actor.max_hp - actor.hp, actor.magic + 12)
            actor.hp += restored
            message = f"{actor.name} відновлює {restored} HP."
        else:
            actor.guarding = True
            message = f"{actor.name} готує захист від наступного удару."
        if opponent.hp == 0:
            s.winner = actor.name
            message += f" Перемагає {actor.name}!"
        else:
            s.active = 1 - s.active
            s.turn += 1
        s.history.append(message)
        return message

    def to_dict(self):
        return asdict(self.state)

    def from_dict(self, payload):
        if not isinstance(payload, dict) or payload.get("version") != 1:
            raise ValueError("Непідтримуваний формат збереження.")
        data = payload.get("state")
        if not isinstance(data, dict):
            raise ValueError("Некоректний стан збереження.")
        roster = data.get("fighters")
        if not isinstance(roster, list) or len(roster) != 2:
            raise ValueError("Сейв повинен містити двох персонажів.")
        players = [Fighter(**item) for item in roster]
        if players[0].code == players[1].code:
            raise ValueError("Повторені персонажі в сейві.")
        active, turn = data.get("active"), data.get("turn")
        if type(active) is not int or active not in (0, 1) or type(turn) is not int or turn < 1:
            raise ValueError("Некоректний номер ходу.")
        if data.get("started") is not True or not isinstance(data.get("history"), list) or not all(isinstance(x, str) for x in data["history"]):
            raise ValueError("Некоректна історія бою.")
        winner = data.get("winner")
        if winner is not None and winner not in [p.name for p in players]:
            raise ValueError("Некоректний переможець.")
        state = GameState(players, active, turn, True, winner, data["history"])
        self.state = state
        return self.status()

    def save(self, path):
        if not self.state.started:
            raise ValueError("Спочатку почніть гру.")
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        content = json.dumps({"version": 1, "state": self.to_dict()}, ensure_ascii=False, indent=2)
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                             prefix=".game-", suffix=".tmp", delete=False) as tmp:
                temp_path = Path(tmp.name)
                tmp.write(content)
            os.replace(temp_path, path)
        finally:
            if temp_path is not None and temp_path.exists():
                temp_path.unlink()
        return path

    def load(self, path):
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return self.from_dict(payload)


def fighter_from_catalog(catalog, code):
    card, _cached = catalog.show(code.lower())
    return TextGame.from_card(card)
