# Каталог персонажів

Тема 1. Консольний каталог персонажів Genshin Impact і власних карток. Потрібен Python 3.10 або новіший. Для CLI достатньо стандартної бібліотеки. Для GUI використовується PySide6.

[Дизайн-документ](docs/design.md)

## Графічний інтерфейс

Для Windows відкрийте термінал у папці проєкту:

```powershell
py -m pip install -r requirements-gui.txt
py -m character_catalog.gui
```

На Linux і macOS використовуйте `python3` замість `py`. Графічне вікно показує прокручувані картки з локальними портретами, пошук і кнопку оновлення каталогу.

## Запуск CLI

Відкрийте термінал у папці проєкту. Для Windows:

```powershell
py -m character_catalog
```

На Linux і macOS використовуйте `python3 -m character_catalog`.

```text
catalog> refresh
catalog> list
catalog> show amber
catalog> portrait amber
catalog> create
catalog> show user:star-keeper
catalog> exit
```

Під час `create` введіть код `star-keeper` або власний код, ім’я, опис і посилання на зображення. Дані зберігаються у `~/.character_catalog/catalog.json`. Для іншого файла використайте `py -m character_catalog --data-file ./catalog.json`.

## Бізнес-компонент

`character_catalog/parser.py` перетворює JSON Genshin API на моделі персонажа, талантів і сузір’їв. Для майбутнього графічного інтерфейсу доступні `CharacterCatalog.list_entries()` і `Character.to_view_data()`. Поля, правила валідації та приклад використання описані в [дизайн-документі](docs/design.md#бізнес-компонент-парсинг-даних-для-графічного-інтерфейсу).

## Кеш портретів

`portrait amber` завантажує портрет у папку `portraits/` поруч із JSON-сховищем і показує шлях до файла. Наступні виклики використовують локальну копію, навіть після перезапуску. Деталі описані в [дизайн-документі](docs/design.md#завантаження-та-кеш-портретів).

## Тестування

```powershell
py -m unittest discover -s tests -v
```


## Фіналізація проєкту: каталог + покрокова гра (практична 18)

**Фінальний дизайн-документ:** [docs/final_design.md](docs/final_design.md). Докладний опис каталогу залишився в [docs/design.md](docs/design.md).

Проєкт має дві підсистеми. Каталог підтримує оновлення переліку Genshin API, CLI `create`, JSON-сховище власних персонажів, кешування портретів і GUI-картки. Гра використовує персонажів каталогу для покрокового бою з історією ходів, чотирма діями та сейвами.

**Запуск текстової гри:**

```powershell
py -m character_catalog.game_cli
```

Команди: `refresh`, `list`, `start amber lisa`, `attack`, `ability`, `heal`, `guard`, `status`, `history`, `save`, `load`, `exit`. Для користувацького персонажа ID має вигляд `user:code`.

**Запуск вікна текстової гри:**

```powershell
py -m pip install -r requirements-gui.txt
py -m character_catalog.game_gui
```

Якщо в каталозі ще немає віддалених персонажів, спершу виконайте `refresh` у CLI каталогу. Створені користувачем персонажі також доступні для гри. Сейв за замовчуванням: `~/.character_catalog/game_save.json`. Кнопки «Зберегти» та «Завантажити» в графічній грі дозволяють вибрати JSON-файл.

**Тести й упаковка:**

```powershell
py -m unittest discover -s tests -v
py -m pip wheel . -w dist
```

Для перевірки Qt у безголовому Linux-середовищі використовуйте `QT_QPA_PLATFORM=offscreen`. Колишні можливості каталогу збережені. На Python потрібна версія **3.10 або новіша**, PySide6 потрібна лише для GUI.

