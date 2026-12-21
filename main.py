import json
import re
import threading
import urllib.error
from pathlib import Path
import customtkinter as ctk
import updater
BASE_DIR = Path(__file__).resolve().parent
BASE_RECIPES_FILE = BASE_DIR / "recipes.json"
VERSIONS_DIR = BASE_DIR / "versions"
SETTINGS_FILE = BASE_DIR / "settings.json"
BASE_VERSION_LABEL = "Базовая (офлайн)"
FALLBACK_VERSIONS = [BASE_VERSION_LABEL, "1.21", "1.20.4", "1.19.4"]
app_state = {
    "version": BASE_VERSION_LABEL,
    "recipes": {},
    "error": None,
    "is_busy": False,
}
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")
def load_settings():
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, dict) else {}
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        return {}
def save_settings(data):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
    except OSError:
        pass
def normalize_query(text):
    cleaned = text.lower().replace("ё", "е")
    cleaned = re.sub(r"[^a-zа-я0-9\s]+", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()
def get_recipes_path(version):
    if version == BASE_VERSION_LABEL:
        return BASE_RECIPES_FILE
    return VERSIONS_DIR / f"{version}.json"
def load_recipes(version):
    file_path = get_recipes_path(version)
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
            return data, None
    except FileNotFoundError:
        if version == BASE_VERSION_LABEL:
            return {}, (
                f"Файл базовых рецептов не найден:\n{file_path}\n\n"
                "Проверьте, что recipes.json лежит рядом с main.py."
            )
        return {}, (
            f"Локальная база для Java {version} ещё не скачана.\n"
            "Нажмите кнопку «Скачать / Обновить» выше — база загрузится в фоне."
        )
    except json.JSONDecodeError as error:
        return {}, (
            f"Ошибка в файле {file_path.name} (строка {error.lineno}):\n{error.msg}"
        )
def set_output(text):
    output_box.configure(state="normal")
    output_box.delete("1.0", "end")
    output_box.insert("1.0", text)
    output_box.configure(state="disabled")
def set_status(text):
    status_label.configure(text=text)
def clear_craft_grid(caption="Сетка крафта 3×3"):
    grid_caption.configure(text=caption)
    for row in grid_cells:
        for slot_frame, slot_label in row:
            slot_frame.configure(fg_color="#212121", border_color="#383838")
            slot_label.configure(text="")
def update_craft_grid(recipe):
    grid_caption.configure(text=f"Сетка крафта: {recipe['name']}")
    grid_data = recipe.get("grid", [])
    for r in range(3):
        for c in range(3):
            slot_frame, slot_label = grid_cells[r][c]
            item_name = ""
            if r < len(grid_data) and c < len(grid_data[r]):
                item_name = grid_data[r][c]

            if item_name:
                slot_frame.configure(fg_color="#2a4734", border_color="#2fa572")
                slot_label.configure(text=item_name, text_color="white")
            else:
                slot_frame.configure(fg_color="#212121", border_color="#383838")
                slot_label.configure(text="")
def set_controls_busy(busy):
    app_state["is_busy"] = busy
    if busy:
        version_menu.configure(state="disabled")
        download_button.configure(state="disabled", text="Загрузка...")
    else:
        version_menu.configure(state="normal")
        button_state = (
            "disabled" if app_state["version"] == BASE_VERSION_LABEL else "normal"
        )
        download_button.configure(state=button_state, text="Скачать / Обновить")
def format_recipe_details(recipe):
    en_suffix = ""
    en_name = recipe.get("en_name")
    if en_name and en_name.lower() != recipe["name"].lower():
        en_suffix = f" ({en_name})"
    lines = [
        f"{recipe['name']}{en_suffix} — получится: {recipe['result_count']} шт.",
        "",
        "Нужные материалы:",
    ]
    for item, count in recipe["ingredients"].items():
        lines.append(f"  • {item}: {count} шт.")
    lines.append("")
    lines.append("Где взять:")
    for item, source in recipe["sources"].items():
        lines.append(f"  • {item}: {source}")
    return "\n".join(lines)
def on_search():
    raw_query = entry.get().strip()
    query = normalize_query(raw_query)
    if not query:
        clear_craft_grid()
        set_output("Сначала введите название предмета (буквы или цифры).")
        return
    if app_state["error"]:
        clear_craft_grid()
        set_output(app_state["error"])
        return
    recipes = app_state["recipes"]
    recipe = recipes.get(query)
    if recipe:
        update_craft_grid(recipe)
        set_output(format_recipe_details(recipe))
        return
    for key, item in recipes.items():
        if (
            normalize_query(key) == query
            or normalize_query(item.get("en_name", "")) == query
        ):
            update_craft_grid(item)
            set_output(format_recipe_details(item))
            return
    matches = [
        item["name"]
        for key, item in recipes.items()
        if query in normalize_query(key)
        or query in normalize_query(item.get("en_name", ""))
    ]
    clear_craft_grid()
    if matches:
        shown = matches[:20]
        found = "\n".join(f"  • {name}" for name in shown)
        extra = (
            f"\n  ...и ещё {len(matches) - 20}. Уточните запрос."
            if len(matches) > 20
            else ""
        )
        set_output(
            f"Точного совпадения нет, но есть похожие предметы:\n{found}{extra}\n\n"
            "Введите полное название."
        )
    else:
        set_output(
            f"Предмет «{raw_query}» не найден в версии {app_state['version']}."
        )
def on_version_change(selected_version, save=True):
    recipes, error = load_recipes(selected_version)
    app_state["version"] = selected_version
    app_state["recipes"] = recipes
    app_state["error"] = error
    if save:
        save_settings({"last_version": selected_version})
    if not app_state["is_busy"]:
        button_state = (
            "disabled" if selected_version == BASE_VERSION_LABEL else "normal"
        )
        download_button.configure(state=button_state)
    if error:
        clear_craft_grid()
        set_status(f"Версия: {selected_version} | база не скачана")
        set_output(error)
        return
    set_status(f"Версия: {selected_version} | предметов в базе: {len(recipes)}")
    if entry.get().strip():
        on_search()
    else:
        clear_craft_grid()
        set_output(
            f"Загружена база «{selected_version}» (предметов: {len(recipes)}).\n"
            "Введите название предмета и нажмите «Найти»."
        )
def start_download():
    version = app_state["version"]
    if app_state["is_busy"] or version == BASE_VERSION_LABEL:
        return
    set_controls_busy(True)
    set_status(f"Запускаю загрузку Java {version}...")
    def worker():
        try:
            _, count, has_ru = updater.download_version_recipes(
                version=version,
                versions_dir=VERSIONS_DIR,
                base_recipes_file=BASE_RECIPES_FILE,
                on_status=lambda msg: app.after(0, set_status, msg),
            )
            app.after(0, finish_download_ok, version, count, has_ru)
        except urllib.error.HTTPError as error:
            app.after(
                0,
                finish_download_error,
                version,
                f"Сервер вернул ошибку HTTP {error.code} ({error.reason}).\n"
                "Возможно, файлы для этой версии ещё не добавлены в репозиторий.",
            )
        except (urllib.error.URLError, TimeoutError) as error:
            app.after(
                0,
                finish_download_error,
                version,
                f"Проблема с сетью или истекло время ожидания:\n{error}\n\n"
                "Проверьте подключение к интернету и попробуйте снова.",
            )
        except json.JSONDecodeError as error:
            app.after(
                0,
                finish_download_error,
                version,
                f"Получен повреждённый JSON (строка {error.lineno}): {error.msg}",
            )
        except Exception as error:
            app.after(
                0,
                finish_download_error,
                version,
                f"Внутренняя ошибка ({type(error).__name__}): {error}",
            )

    threading.Thread(target=worker, daemon=True).start()
def finish_download_ok(version, count, has_ru):
    set_controls_busy(False)
    on_version_change(version, save=False)
    lang_note = "русский перевод подключён" if has_ru else "только английские названия"
    set_status(
        f"Версия {version} обновлена! Рецептов: {count} ({lang_note})."
    )
def finish_download_error(version, error_text):
    set_controls_busy(False)
    clear_craft_grid()
    set_status(f"Не удалось скачать базу для {version}.")
    set_output(f"Ошибка при загрузке версии {version}:\n{error_text}")
def start_versions_refresh():
    def worker():
        try:
            java_versions = updater.fetch_java_versions()
            if java_versions:
                all_versions = [BASE_VERSION_LABEL] + java_versions
                app.after(0, apply_versions_list, all_versions)
        except Exception:
            pass

    threading.Thread(target=worker, daemon=True).start()
def apply_versions_list(versions_list):
    current = app_state["version"]
    if current not in versions_list:
        versions_list = [versions_list[0], current] + versions_list[1:]
    version_menu.configure(values=versions_list)
    version_menu.set(current)
    latest = versions_list[1] if len(versions_list) > 1 else ""
    if not app_state["is_busy"] and latest:
        if app_state["error"]:
            count_note = "база не скачана"
        else:
            count_note = f"предметов: {len(app_state['recipes'])}"
        set_status(
            f"Версия: {current} | {count_note} "
            f"| доступно версий Java: {len(versions_list) - 1} (свежая: {latest})"
        )
saved_settings = load_settings()
saved_version = saved_settings.get("last_version", BASE_VERSION_LABEL)
if not isinstance(saved_version, str) or not saved_version.strip():
    saved_version = BASE_VERSION_LABEL

initial_versions = list(FALLBACK_VERSIONS)
if saved_version not in initial_versions:
    initial_versions.append(saved_version)
app = ctk.CTk()
app.title("Minecraft-Craft")
app.geometry("820x640")
app.minsize(560, 520)
title_label = ctk.CTkLabel(
    app,
    text="Minecraft Craft Helper (Java Edition)",
    font=ctk.CTkFont(size=22, weight="bold"),
)
title_label.pack(pady=(16, 8))
version_frame = ctk.CTkFrame(app, fg_color="transparent")
version_frame.pack(fill="x", padx=20, pady=(0, 4))
version_label = ctk.CTkLabel(
    version_frame,
    text="Версия Java:",
    font=ctk.CTkFont(size=14),
)
version_label.pack(side="left", padx=(0, 10))
version_menu = ctk.CTkOptionMenu(
    version_frame,
    values=initial_versions,
    command=on_version_change,
    width=190,
)
version_menu.pack(side="left", padx=(0, 10))
version_menu.set(saved_version)
download_button = ctk.CTkButton(
    version_frame,
    text="Скачать / Обновить",
    width=170,
    command=start_download,
    state="disabled",
)
download_button.pack(side="left")
status_label = ctk.CTkLabel(
    app,
    text="",
    font=ctk.CTkFont(size=12),
    text_color="gray70",
    anchor="w",
)
status_label.pack(fill="x", padx=20, pady=(0, 8))
search_frame = ctk.CTkFrame(app, fg_color="transparent")
search_frame.pack(fill="x", padx=20, pady=(0, 10))
entry = ctk.CTkEntry(
    search_frame,
    placeholder_text="Введите предмет (на русском или английском)...",
    height=38,
)
entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
entry.bind("<Return>", lambda event: on_search())
search_button = ctk.CTkButton(
    search_frame,
    text="Найти",
    width=100,
    height=38,
    command=on_search,
)
search_button.pack(side="right")
craft_frame = ctk.CTkFrame(app)
craft_frame.pack(fill="x", padx=20, pady=(0, 10))
grid_caption = ctk.CTkLabel(
    craft_frame,
    text="Сетка крафта 3×3",
    font=ctk.CTkFont(size=13, weight="bold"),
    anchor="w",
)
grid_caption.pack(fill="x", padx=12, pady=(8, 4))
grid_area = ctk.CTkFrame(craft_frame, fg_color="transparent")
grid_area.pack(fill="x", padx=10, pady=(0, 10))
for i in range(3):
    grid_area.grid_columnconfigure(i, weight=1, uniform="slot")
    grid_area.grid_rowconfigure(i, weight=1, uniform="slot")
grid_cells = []
for r in range(3):
    row_cells = []
    for c in range(3):
        slot_frame = ctk.CTkFrame(
            grid_area,
            height=54,
            fg_color="#212121",
            border_width=1,
            border_color="#383838",
            corner_radius=6,
        )
        slot_frame.grid(row=r, column=c, padx=3, pady=3, sticky="nsew")
        slot_frame.grid_propagate(False)
        slot_label = ctk.CTkLabel(
            slot_frame,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="white",
            wraplength=160,
            justify="center",
        )
        slot_label.place(relx=0.5, rely=0.5, anchor="center")
        row_cells.append((slot_frame, slot_label))
    grid_cells.append(row_cells)
output_box = ctk.CTkTextbox(
    app,
    font=ctk.CTkFont(size=14),
    wrap="word",
)
output_box.pack(fill="both", expand=True, padx=20, pady=(0, 16))
on_version_change(saved_version, save=False)
start_versions_refresh()
app.mainloop()