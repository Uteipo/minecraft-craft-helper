# Minecraft Craft Helper

Десктопное приложение на Python и `customtkinter`, которое показывает рецепт крафта в сетке 3×3, нужные материалы и подсказки, где их добыть.

## Возможности

- **Офлайн-база (`recipes.json`)** — 43 базовых рецепта выживания, работает без интернета.
- **Выбор версии Java Edition** — загрузка баз рецептов из `PrismarineJS/minecraft-data` с попыткой подтянуть русские названия предметов (`InventivetalentDev/minecraft-assets`).
- **Фоновое обновление** — скачивание идёт в отдельном потоке с безопасной передачей обновлений в интерфейс через очередь (`queue.Queue`), поэтому окно не зависает.
- **Сетка крафта 3×3** — наглядное отображение слотов верстака с адаптивным переносом длинных названий.
- **Умный поиск** — на русском и английском языках, с нормализацией запроса (`ё`/`е`, пробелы, знаки препинания) и подсказкой похожих предметов.
- **Запоминание версии** — последняя выбранная версия сохраняется в `settings.json` (работает и в собранном `.exe`).

## Структура проекта

```text
├── main.py              # Интерфейс (customtkinter), сетка 3×3 и поиск
├── updater.py           # Загрузка версий и рецептов из GitHub, атомарная запись JSON
├── recipes.json         # Встроенная офлайн-база (43 рецепта)
├── Minecraft-Craft.spec # Конфигурация сборки в .exe (PyInstaller)
├── requirements.txt     # Зависимости
└── LICENSE              # Лицензия MIT
```

## Установка и запуск (Windows)

Клонируйте репозиторий и перейдите в папку:

```powershell
git clone https://github.com/Uteipo/minecraft-craft-helper.git
cd minecraft-craft-helper
```

Установите зависимости:

```powershell
py -m pip install -r requirements.txt
```

Запустите приложение:

```powershell
py main.py
```

## Сборка в `.exe`

```powershell
py -m pip install pyinstaller
py -m PyInstaller --noconfirm Minecraft-Craft.spec
```

Готовый файл появится в `dist/Minecraft-Craft.exe`. Скачанные базы версий (`versions/`) и файл настроек (`settings.json`) сохраняются рядом с `.exe` (а если папка недоступна для записи — в `%LOCALAPPDATA%\MinecraftCraftHelper`).

## Технологии

- Python (проверено на 3.15)
- `customtkinter`
- Стандартная библиотека: `json`, `os`, `queue`, `re`, `sys`, `tempfile`, `threading`, `urllib.request`, `pathlib`

## Планы

- Кликабельные ячейки в сетке крафта для перехода к рецептам материалов.
- Поддержка альтернативных рецептов и переплавки в печи.
