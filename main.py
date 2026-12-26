import json
import os
import queue
import sys
import tempfile
import threading
import tkinter as tk
import urllib.error
from pathlib import Path

import customtkinter as ctk

import icons
import updater

BASE_VERSION_LABEL = "Базовая (офлайн)"
FALLBACK_VERSIONS = [BASE_VERSION_LABEL, "1.21", "1.20.4", "1.19.4"]
UI_POLL_INTERVAL_MS = 50


def _is_dir_writable(path):
    try:
        path.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path, prefix=".mch_write_", delete=True):
            return True
    except OSError:
        return False


def resolve_paths():
    if getattr(sys, "frozen", False):
        resource_dir = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
        exe_dir = Path(sys.executable).resolve().parent
        if _is_dir_writable(exe_dir):
            data_dir = exe_dir
        else:
            local_app_data = os.environ.get("LOCALAPPDATA") or str(Path.home())
            data_dir = Path(local_app_data) / "MinecraftCraftHelper"
    else:
        resource_dir = data_dir = Path(__file__).resolve().parent

    return (
        resource_dir / "recipes.json",
        data_dir / "versions",
        data_dir / "settings.json",
        data_dir / "icons",
    )


BASE_RECIPES_FILE, VERSIONS_DIR, SETTINGS_FILE, USER_ICONS_DIR = resolve_paths()

normalize_query = updater.normalize_text


def is_valid_version(version):
    return version == BASE_VERSION_LABEL or (
        isinstance(version, str) and bool(updater.RELEASE_VERSION_RE.match(version))
    )


def load_settings():
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, dict) else {}
    except (FileNotFoundError, OSError, json.JSONDecodeError, ValueError):
        return {}


def save_settings(updates):
    if not isinstance(updates, dict):
        return
    try:
        current = load_settings()
        current.update(updates)
        updater.write_json_atomic(SETTINGS_FILE, current)
    except OSError:
        pass


def get_recipes_path(version):
    if version == BASE_VERSION_LABEL:
        return BASE_RECIPES_FILE
    if not is_valid_version(version):
        raise ValueError(f"Недопустимое имя версии: {version!r}")
    return VERSIONS_DIR / f"{version}.json"


def validate_recipes_data(data):
    if not isinstance(data, dict):
        return "Ожидался словарь рецептов (JSON-объект)."
    for key, recipe in data.items():
        if not isinstance(key, str) or not isinstance(recipe, dict):
            return f"Некорректная запись рецепта: {key!r}."
        if not isinstance(recipe.get("name"), str):
            return f"В рецепте {key!r} отсутствует корректное поле 'name'."
        result_count = recipe.get("result_count")
        if (
            not isinstance(result_count, int)
            or isinstance(result_count, bool)
            or result_count <= 0
        ):
            return f"В рецепте {key!r} некорректное поле 'result_count'."
        if not isinstance(recipe.get("ingredients"), dict):
            return f"В рецепте {key!r} некорректное поле 'ingredients'."
        if not isinstance(recipe.get("sources"), dict):
            return f"В рецепте {key!r} некорректное поле 'sources'."
        if not isinstance(recipe.get("grid"), list):
            return f"В рецепте {key!r} некорректное поле 'grid'."
    return None


def load_recipes(version):
    if not is_valid_version(version):
        return {}, f"Некорректное имя версии: {version!r}."

    file_path = get_recipes_path(version)
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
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
    except (OSError, UnicodeDecodeError) as error:
        return {}, f"Не удалось прочитать файл {file_path.name}:\n{error}"

    validation_error = validate_recipes_data(data)
    if validation_error:
        return {}, f"Ошибка структуры в файле {file_path.name}:\n{validation_error}"

    return data, None


def get_recipe_variants(recipe):
    variants = recipe.get("variants")
    if isinstance(variants, list) and variants:
        valid = [v for v in variants if isinstance(v, dict) and isinstance(v.get("grid"), list) and isinstance(v.get("ingredients"), dict)]
        if valid:
            return valid
    return [
        {
            "result_count": recipe["result_count"],
            "grid": recipe["grid"],
            "grid_ids": recipe.get("grid_ids", []),
            "ingredients": recipe["ingredients"],
        }
    ]


def format_recipe_details(recipe, variant_idx=0):
    variants = get_recipe_variants(recipe)
    safe_idx = max(0, min(variant_idx, len(variants) - 1))
    active = variants[safe_idx]

    en_suffix = ""
    en_name = recipe.get("en_name")
    if isinstance(en_name, str) and en_name and en_name.lower() != recipe["name"].lower():
        en_suffix = f" ({en_name})"

    variant_suffix = f" [вариант {safe_idx + 1}/{len(variants)}]" if len(variants) > 1 else ""
    lines = [
        f"{recipe['name']}{en_suffix} — получится: {active.get('result_count', recipe['result_count'])} шт.{variant_suffix}",
        "",
        "Нужные материалы:",
    ]
    active_ings = active["ingredients"]
    for item, count in active_ings.items():
        lines.append(f"  • {item}: {count} шт.")

    base_sources = recipe.get("sources", {})
    alt_sources = recipe.get("alt_sources", {})
    lines.append("")
    lines.append("Где взять:")
    for item in active_ings:
        tip = (
            base_sources.get(item)
            or alt_sources.get(item)
            or "Добывается в мире, переплавляется в печи или находится в структурах."
        )
        lines.append(f"  • {item}: {tip}")

    if len(variants) > 1:
        other_ings = []
        for idx, var in enumerate(variants):
            if idx == safe_idx:
                continue
            for ing in var["ingredients"]:
                if ing not in active_ings and ing not in other_ings:
                    other_ings.append(ing)
        if other_ings:
            shown = ", ".join(other_ings[:8])
            extra = f" и ещё {len(other_ings) - 8}" if len(other_ings) > 8 else ""
            lines.append("")
            lines.append(
                f"Другие варианты ({len(variants)} шт., переключаются кнопками ◀ ▶): {shown}{extra}."
            )

    return "\n".join(lines)


def merge_versions_list(versions_list, current):
    """Возвращает (список_для_меню, свежая_версия, число_версий_java)."""
    latest = versions_list[1] if len(versions_list) > 1 else ""
    java_count = max(0, len(versions_list) - 1)
    result = list(versions_list)
    if current not in result:
        result = [result[0], current] + result[1:]
    return result, latest, java_count


class SlotTooltip:
    """Всплывающая подсказка с полным названием предмета при наведении на ячейку."""

    def __init__(self, root):
        self.root = root
        self._window = None
        self._after_id = None
        self._active_text = ""

    def schedule(self, widget, text):
        self.hide()
        if not text:
            return
        self._active_text = text
        self._after_id = self.root.after(180, lambda: self._show(widget, text))

    def _show(self, widget, text):
        self._after_id = None
        if not text or not widget.winfo_exists():
            return
        x = widget.winfo_rootx() + widget.winfo_width() // 2
        y = widget.winfo_rooty() - 6

        win = tk.Toplevel(self.root)
        win.wm_overrideredirect(True)
        win.wm_attributes("-topmost", True)
        win.configure(bg="#2fa572")

        inner = tk.Label(
            win,
            text=text,
            bg="#1a1a1a",
            fg="#ffffff",
            font=("Segoe UI", 10),
            padx=8,
            pady=4,
        )
        inner.pack(padx=1, pady=1)

        win.update_idletasks()
        w = win.winfo_width()
        h = win.winfo_height()
        win.wm_geometry(f"+{max(0, x - w // 2)}+{max(0, y - h)}")
        self._window = win

    def hide(self):
        if self._after_id is not None:
            try:
                self.root.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        if self._window is not None:
            try:
                self._window.destroy()
            except Exception:
                pass
            self._window = None
        self._active_text = ""


def main():
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("green")

    app_state = {
        "version": BASE_VERSION_LABEL,
        "recipes": {},
        "error": None,
        "is_busy": False,
        "closing": False,
        "poll_job": None,
        "current_recipe_name": "",
        "current_recipe": None,
        "variant_idx": 0,
    }
    ui_queue = queue.Queue()
    icon_manager = icons.IconManager(user_icons_dir=USER_ICONS_DIR, size=icons.ICON_SIZE)

    def enqueue_ui(callback, *args):
        ui_queue.put((callback, args))

    def set_output(text):
        output_box.configure(state="normal")
        output_box.delete("1.0", "end")
        output_box.insert("1.0", text)
        output_box.configure(state="disabled")

    def set_status(text):
        status_label.configure(text=text)

    def copy_to_clipboard(text):
        if not text:
            return
        app.clipboard_clear()
        app.clipboard_append(text)
        app.update_idletasks()
        set_status(f"Скопировано: {text}")

    def _make_context_menu():
        return tk.Menu(
            app,
            tearoff=0,
            bg="#262626",
            fg="#f0f0f0",
            activebackground="#2fa572",
            activeforeground="#ffffff",
            disabledforeground="#7a7a7a",
            relief="flat",
            bd=1,
            font=("Segoe UI", 10),
        )

    def _show_popup(menu, event):
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _handle_ctrl_shortcuts(event, widget, editable):
        # Windows: Control = 0x4, пропускаем AltGr (0x20000)
        if not (event.state & 0x4) or (event.state & 0x20000):
            return None
        code = event.keycode
        # Физические keycode работают одинаково в EN и RU раскладках:
        # 67 = C, 86 = V, 88 = X, 65 = A
        if code == 67:
            widget.event_generate("<<Copy>>")
            return "break"
        if code == 65:
            if isinstance(widget, tk.Entry):
                widget.select_range(0, "end")
                widget.icursor("end")
            else:
                widget.tag_add("sel", "1.0", "end-1c")
                widget.mark_set("insert", "end-1c")
            return "break"
        if editable and code == 86:
            widget.event_generate("<<Paste>>")
            return "break"
        if editable and code == 88:
            widget.event_generate("<<Cut>>")
            return "break"
        return None

    def _update_variant_controls(total, idx):
        if total > 1:
            variant_label.configure(text=f"{idx + 1} / {total}")
            variant_controls.pack(side="right")
        else:
            variant_controls.pack_forget()

    def clear_craft_grid(caption="Сетка крафта 3×3"):
        tooltip.hide()
        app_state["current_recipe_name"] = ""
        app_state["current_recipe"] = None
        app_state["variant_idx"] = 0
        _update_variant_controls(0, 0)
        grid_caption.configure(text=caption)
        for row in grid_cells:
            for cell in row:
                cell["frame"].configure(fg_color="#212121", border_color="#383838")
                cell["icon_label"].place_forget()
                cell["text_label"].place_forget()
                cell["text_label"].configure(text="")
                cell["item_name"] = ""

    def update_craft_grid(recipe, variant_idx=0):
        tooltip.hide()
        variants = get_recipe_variants(recipe)
        safe_idx = variant_idx % len(variants)
        active = variants[safe_idx]

        app_state["current_recipe"] = recipe
        app_state["current_recipe_name"] = recipe["name"]
        app_state["variant_idx"] = safe_idx
        _update_variant_controls(len(variants), safe_idx)
        grid_caption.configure(text=f"Сетка крафта: {recipe['name']}")
        grid_data = active.get("grid", [])
        grid_ids = active.get("grid_ids", [])

        for r in range(3):
            for c in range(3):
                cell = grid_cells[r][c]
                item_name = ""
                raw_name = ""
                if (
                    r < len(grid_data)
                    and isinstance(grid_data[r], list)
                    and c < len(grid_data[r])
                ):
                    item_name = grid_data[r][c] or ""
                if (
                    r < len(grid_ids)
                    and isinstance(grid_ids[r], list)
                    and c < len(grid_ids[r])
                ):
                    raw_name = grid_ids[r][c] or ""

                if item_name:
                    item_str = str(item_name)
                    cell["item_name"] = item_str
                    cell["frame"].configure(fg_color="#2a4734", border_color="#2fa572")
                    ctk_icon = icon_manager.get_ctk_icon(item_str, raw_name=raw_name)
                    if ctk_icon is not None:
                        cell["icon_label"].configure(image=ctk_icon)
                        cell["icon_label"].place(relx=0.5, rely=0.38, anchor="center")
                        cell["text_label"].configure(text=item_str, text_color="#e8f0eb")
                        cell["text_label"].place(relx=0.5, rely=0.82, anchor="center")
                    else:
                        cell["icon_label"].place_forget()
                        cell["text_label"].configure(text=item_str, text_color="white")
                        cell["text_label"].place(relx=0.5, rely=0.5, anchor="center")
                else:
                    cell["item_name"] = ""
                    cell["frame"].configure(fg_color="#212121", border_color="#383838")
                    cell["icon_label"].place_forget()
                    cell["text_label"].place_forget()
                    cell["text_label"].configure(text="")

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
            en_name = item.get("en_name") if isinstance(item.get("en_name"), str) else ""
            if (
                normalize_query(key) == query
                or normalize_query(item["name"]) == query
                or (en_name and normalize_query(en_name) == query)
            ):
                update_craft_grid(item)
                set_output(format_recipe_details(item))
                return

        matches = []
        for key, item in recipes.items():
            en_name = item.get("en_name") if isinstance(item.get("en_name"), str) else ""
            if (
                query in normalize_query(key)
                or query in normalize_query(item["name"])
                or (en_name and query in normalize_query(en_name))
            ):
                matches.append(item["name"])

        matches = sorted(dict.fromkeys(matches), key=str.lower)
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
        if not is_valid_version(selected_version):
            selected_version = BASE_VERSION_LABEL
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

    def finish_download_ok(version, count, has_ru):
        set_controls_busy(False)
        on_version_change(version, save=False)
        lang_note = "русский перевод подключён" if has_ru else "только английские названия"
        set_status(f"Версия {version} обновлена! Рецептов: {count} ({lang_note}).")

    def finish_download_error(version, error_text):
        set_controls_busy(False)
        clear_craft_grid()
        set_status(f"Не удалось скачать базу для {version}.")
        set_output(f"Ошибка при загрузке версии {version}:\n{error_text}")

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
                    on_status=lambda msg: enqueue_ui(set_status, msg),
                )
                enqueue_ui(finish_download_ok, version, count, has_ru)
            except urllib.error.HTTPError as error:
                enqueue_ui(
                    finish_download_error,
                    version,
                    f"Сервер вернул ошибку HTTP {error.code} ({error.reason}).\n"
                    "Возможно, файлы для этой версии ещё не добавлены в репозиторий.",
                )
            except (urllib.error.URLError, TimeoutError, OSError) as error:
                enqueue_ui(
                    finish_download_error,
                    version,
                    f"Проблема с сетью, файлами или временем ожидания:\n{error}\n\n"
                    "Проверьте подключение к интернету и попробуйте снова.",
                )
            except json.JSONDecodeError as error:
                enqueue_ui(
                    finish_download_error,
                    version,
                    f"Получен повреждённый JSON (строка {error.lineno}): {error.msg}",
                )
            except Exception as error:
                enqueue_ui(
                    finish_download_error,
                    version,
                    f"Внутренняя ошибка ({type(error).__name__}): {error}",
                )

        threading.Thread(target=worker, daemon=True).start()

    def apply_versions_list(versions_list):
        current = app_state["version"]
        menu_values, latest, java_count = merge_versions_list(versions_list, current)
        version_menu.configure(values=menu_values)
        version_menu.set(current)
        if not app_state["is_busy"] and latest:
            if app_state["error"]:
                count_note = "база не скачана"
            else:
                count_note = f"предметов: {len(app_state['recipes'])}"
            set_status(
                f"Версия: {current} | {count_note} "
                f"| доступно версий Java: {java_count} (свежая: {latest})"
            )

    def start_versions_refresh():
        def worker():
            try:
                java_versions = updater.fetch_java_versions()
                if java_versions:
                    all_versions = [BASE_VERSION_LABEL] + java_versions
                    enqueue_ui(apply_versions_list, all_versions)
            except Exception:
                pass

        threading.Thread(target=worker, daemon=True).start()

    def poll_ui_queue():
        if app_state["closing"]:
            return
        while True:
            try:
                callback, args = ui_queue.get_nowait()
            except queue.Empty:
                break
            callback(*args)
        if not app_state["closing"]:
            app_state["poll_job"] = app.after(UI_POLL_INTERVAL_MS, poll_ui_queue)

    def on_close():
        app_state["closing"] = True
        tooltip.hide()
        poll_job = app_state.get("poll_job")
        if poll_job is not None:
            try:
                app.after_cancel(poll_job)
            except Exception:
                pass
        app.destroy()

    saved_settings = load_settings()
    saved_version = saved_settings.get("last_version", BASE_VERSION_LABEL)
    if not isinstance(saved_version, str) or not is_valid_version(saved_version.strip()):
        saved_version = BASE_VERSION_LABEL
    else:
        saved_version = saved_version.strip()

    initial_versions = list(FALLBACK_VERSIONS)
    if saved_version not in initial_versions:
        initial_versions.append(saved_version)

    app = ctk.CTk()
    app.title("Minecraft-Craft")
    app.geometry("820x690")
    app.minsize(560, 560)
    app.protocol("WM_DELETE_WINDOW", on_close)

    tooltip = SlotTooltip(app)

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

    entry_inner = entry._entry
    entry_inner.bind(
        "<KeyPress>",
        lambda event: _handle_ctrl_shortcuts(event, entry_inner, editable=True),
    )

    def _select_all_entry():
        entry_inner.focus_set()
        entry_inner.select_range(0, "end")
        entry_inner.icursor("end")

    def _paste_into_entry():
        entry_inner.focus_set()
        entry_inner.event_generate("<<Paste>>")

    def _show_entry_menu(event):
        entry_inner.focus_set()
        has_sel = entry_inner.selection_present()
        menu = _make_context_menu()
        menu.add_command(
            label="Копировать",
            state="normal" if has_sel else "disabled",
            command=lambda: entry_inner.event_generate("<<Copy>>"),
        )
        menu.add_command(
            label="Вырезать",
            state="normal" if has_sel else "disabled",
            command=lambda: entry_inner.event_generate("<<Cut>>"),
        )
        menu.add_command(label="Вставить", command=_paste_into_entry)
        menu.add_separator()
        menu.add_command(label="Выделить всё", command=_select_all_entry)
        _show_popup(menu, event)

    entry_inner.bind("<Button-3>", _show_entry_menu)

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

    def switch_variant(delta):
        recipe = app_state.get("current_recipe")
        if not recipe:
            return
        variants = get_recipe_variants(recipe)
        if len(variants) <= 1:
            return
        new_idx = (app_state["variant_idx"] + delta) % len(variants)
        update_craft_grid(recipe, variant_idx=new_idx)
        set_output(format_recipe_details(recipe, variant_idx=new_idx))

    craft_header = ctk.CTkFrame(craft_frame, fg_color="transparent")
    craft_header.pack(fill="x", padx=12, pady=(8, 4))

    grid_caption = ctk.CTkLabel(
        craft_header,
        text="Сетка крафта 3×3",
        font=ctk.CTkFont(size=13, weight="bold"),
        anchor="w",
    )
    grid_caption.pack(side="left", fill="x", expand=True)

    variant_controls = ctk.CTkFrame(craft_header, fg_color="transparent")
    prev_variant_btn = ctk.CTkButton(
        variant_controls,
        text="◀",
        width=30,
        height=24,
        command=lambda: switch_variant(-1),
    )
    prev_variant_btn.pack(side="left")
    variant_label = ctk.CTkLabel(
        variant_controls,
        text="1 / 1",
        font=ctk.CTkFont(size=12),
        width=48,
    )
    variant_label.pack(side="left", padx=4)
    next_variant_btn = ctk.CTkButton(
        variant_controls,
        text="▶",
        width=30,
        height=24,
        command=lambda: switch_variant(1),
    )
    next_variant_btn.pack(side="left")

    def _show_caption_menu(event):
        name = app_state["current_recipe_name"]
        if not name:
            return
        menu = _make_context_menu()
        menu.add_command(
            label=f"Копировать «{name}»",
            command=lambda: copy_to_clipboard(name),
        )
        _show_popup(menu, event)

    grid_caption.bind("<Button-3>", _show_caption_menu)
    if hasattr(grid_caption, "_label"):
        grid_caption._label.bind("<Button-3>", _show_caption_menu)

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
                height=78,
                fg_color="#212121",
                border_width=1,
                border_color="#383838",
                corner_radius=6,
            )
            slot_frame.grid(row=r, column=c, padx=3, pady=3, sticky="nsew")
            slot_frame.grid_propagate(False)

            icon_label = ctk.CTkLabel(slot_frame, text="")
            text_label = ctk.CTkLabel(
                slot_frame,
                text="",
                font=ctk.CTkFont(size=11),
                text_color="#e8f0eb",
                wraplength=150,
                justify="center",
            )

            cell = {
                "frame": slot_frame,
                "icon_label": icon_label,
                "text_label": text_label,
                "item_name": "",
            }

            def _bind_cell_events(cell_ref):
                frame = cell_ref["frame"]
                last_width = {"value": 0}

                def _on_configure(event):
                    if event.width <= 20:
                        return
                    target = max(80, event.width - 14)
                    if target != last_width["value"]:
                        last_width["value"] = target
                        cell_ref["text_label"].configure(wraplength=target)

                def _on_enter(_event):
                    if cell_ref["item_name"]:
                        tooltip.schedule(frame, cell_ref["item_name"])

                def _on_leave(_event):
                    tooltip.hide()

                def _on_right_click(event):
                    tooltip.hide()
                    name = cell_ref["item_name"]
                    if not name:
                        return
                    menu = _make_context_menu()
                    menu.add_command(
                        label=f"Копировать «{name}»",
                        command=lambda: copy_to_clipboard(name),
                    )
                    _show_popup(menu, event)

                frame.bind("<Configure>", _on_configure)
                event_targets = [frame]
                for lbl in (cell_ref["icon_label"], cell_ref["text_label"]):
                    event_targets.append(lbl)
                    if hasattr(lbl, "_label"):
                        event_targets.append(lbl._label)
                for w in event_targets:
                    w.bind("<Enter>", _on_enter)
                    w.bind("<Leave>", _on_leave)
                    w.bind("<ButtonPress-1>", _on_leave)
                    w.bind("<Button-3>", _on_right_click)

            _bind_cell_events(cell)
            row_cells.append(cell)
        grid_cells.append(row_cells)

    output_box = ctk.CTkTextbox(
        app,
        font=ctk.CTkFont(size=14),
        wrap="word",
    )
    output_box.pack(fill="both", expand=True, padx=20, pady=(0, 16))

    output_inner = output_box._textbox
    output_inner.bind(
        "<KeyPress>",
        lambda event: _handle_ctrl_shortcuts(event, output_inner, editable=False),
    )

    def _select_all_output():
        output_inner.focus_set()
        output_inner.tag_add("sel", "1.0", "end-1c")
        output_inner.mark_set("insert", "end-1c")

    def _show_output_menu(event):
        output_inner.focus_set()
        has_sel = bool(output_inner.tag_ranges("sel"))
        menu = _make_context_menu()
        menu.add_command(
            label="Копировать",
            state="normal" if has_sel else "disabled",
            command=lambda: output_inner.event_generate("<<Copy>>"),
        )
        menu.add_command(label="Выделить всё", command=_select_all_output)
        _show_popup(menu, event)

    output_inner.bind("<Button-3>", _show_output_menu)

    on_version_change(saved_version, save=False)
    app_state["poll_job"] = app.after(UI_POLL_INTERVAL_MS, poll_ui_queue)
    start_versions_refresh()
    app.mainloop()


if __name__ == "__main__":
    main()
