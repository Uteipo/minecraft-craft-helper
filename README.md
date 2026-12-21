# Minecraft-Craft
A Python-based tool that helps you find crafting recipes in Minecraft. Just type what you want to craft — the app shows the recipe and where to get the materials. Built with CustomTkinter and a JSON database of 1000+ recipes.
Приложение на Python, которое помогает найти рецепт крафта в Minecraft. Вводишь название предмета — программа показывает рецепт и подсказывает, где взять материалы. Сделано на CustomTkinter, база рецептов — в JSON.
<img width="819" height="670" alt="image" src="https://github.com/user-attachments/assets/785bf7b0-a0fd-4f09-8572-b3201197f286" />
# Minecraft Craft Helper (Java Edition)

Десктопное приложение на Python и `customtkinter`, которое показывает рецепт крафта в сетке 3×3, нужные материалы и подсказки, где их добыть.

![Скриншот Minecraft Craft Helper](assets/screenshot.png)

## Возможности
- **Офлайн-база (`recipes.json`)** — 43 базовых рецепта выживания, работает без интернета.
- **Выбор версии Java Edition** — загрузка баз рецептов из `PrismarineJS/minecraft-data` с попыткой подтянуть русские названия предметов (`minecraft-assets`).
- **Фоновое обновление** — скачивание идёт в отдельном потоке (`threading`), поэтому окно не зависает.
- **Сетка крафта 3×3** — наглядное отображение слотов верстака.
- **Умный поиск** — на русском и английском языках, с очисткой запроса через регулярные выражения (пробелы, знаки препинания, `ё`/`е`) и подсказкой похожих предметов.
- **Запоминание версии** — последняя выбранная версия сохраняется в `settings.json`.

## Структура проекта

```text
├── main.py            # Интерфейс (customtkinter), сетка 3×3 и поиск
├── updater.py         # Загрузка версий и рецептов из GitHub в фоне
├── recipes.json       # Встроенная офлайн-база (43 рецепта)
├── requirements.txt   # Зависимости
└── assets/
    └── screenshot.png # Скриншот приложения
Установка и запуск (Windows)
Клонируйте репозиторий и перейдите в папку:

PowerShell
git clone [https://github.com/ТВОЙ_НИК/minecraft-craft-helper.git](https://github.com/ТВОЙ_НИК/minecraft-craft-helper.git)
cd minecraft-craft-helper
Установите зависимость:

PowerShell
py -m pip install -r requirements.txt
Запустите приложение:

PowerShell
py main.py
Технологии
Python (проверено на 3.15)

customtkinter

Стандартная библиотека: json, re, threading, urllib.request, pathlib

Планы
Кликабельные ячейки в сетке крафта для перехода к рецептам материалов.

Поддержка альтернативных рецептов и переплавки в печи.

Сборка в .exe для запуска без VS Code.


> Не забудь заменить `ТВОЙ_НИК/minecraft-craft-helper` на реальную ссылку своего репозитория, когда создашь его на следующем шаге.

*Проверка:* в VS Code нажми **`Ctrl + Shift + V`** — откроется предпросмотр `README.md`, где должны быть нормальные заголовки, списки и картинка.

---

### 2. Проверь, установлен ли Git

В терминале VS Code выполни:

```powershell
git --version
