import json
import re
import urllib.error
import urllib.request
from pathlib import Path

DATA_PATHS_URL = (
    "https://raw.githubusercontent.com/PrismarineJS/minecraft-data/master/data/dataPaths.json"
)
MC_DATA_BASE = (
    "https://raw.githubusercontent.com/PrismarineJS/minecraft-data/master/data"
)
RU_LANG_URL = (
    "https://raw.githubusercontent.com/InventivetalentDev/minecraft-assets/"
    "{version}/assets/minecraft/lang/ru_ru.json"
)

# Регулярка пропускает только чистые релизы (например: 1.21, 1.21.4) и отсекает снапшоты (24w14a)
RELEASE_VERSION_RE = re.compile(r"^\d+\.\d+(?:\.\d+)?$")


def fetch_json(url, timeout=15):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "MinecraftCraftHelper/1.0"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def version_sort_key(version):
    return tuple(int(part) for part in version.split("."))


def fetch_java_versions():
    data_paths = fetch_json(DATA_PATHS_URL)
    pc_versions = data_paths.get("pc", {})

    valid_versions = [
        ver
        for ver, info in pc_versions.items()
        if RELEASE_VERSION_RE.match(ver)
        and isinstance(info, dict)
        and "items" in info
        and "recipes" in info
    ]
    valid_versions.sort(key=version_sort_key, reverse=True)
    return valid_versions


def load_base_sources(base_recipes_file):
    """Забирает готовые подсказки 'где взять' из локального recipes.json."""
    sources_map = {}
    if not Path(base_recipes_file).exists():
        return sources_map

    try:
        with open(base_recipes_file, "r", encoding="utf-8") as file:
            base_data = json.load(file)
        for recipe in base_data.values():
            for item_name, tip in recipe.get("sources", {}).items():
                sources_map[item_name.lower()] = tip
    except (OSError, json.JSONDecodeError):
        pass

    return sources_map


def extract_item_id(slot):
    """Достаёт числовой ID предмета из разных форматов слота в minecraft-data."""
    if slot is None:
        return None
    if isinstance(slot, int):
        return slot
    if isinstance(slot, dict):
        return slot.get("id")
    if isinstance(slot, list) and slot:
        return extract_item_id(slot[0])
    return None


def download_version_recipes(version, versions_dir, base_recipes_file, on_status=None):
    def notify(text):
        if on_status:
            on_status(text)

    notify(f"Ищу файлы для Java {version}...")
    data_paths = fetch_json(DATA_PATHS_URL)
    pc_info = data_paths.get("pc", {}).get(version)

    if not pc_info or "items" not in pc_info or "recipes" not in pc_info:
        raise ValueError(f"В базе minecraft-data нет рецептов для версии {version}.")

    notify(f"Скачиваю список предметов ({version})...")
    items_url = f"{MC_DATA_BASE}/{pc_info['items']}/items.json"
    raw_items = fetch_json(items_url)

    notify(f"Скачиваю рецепты ({version})...")
    recipes_url = f"{MC_DATA_BASE}/{pc_info['recipes']}/recipes.json"
    raw_recipes = fetch_json(recipes_url)

    notify(f"Пробую загрузить русский перевод ({version})...")
    try:
        ru_lang = fetch_json(RU_LANG_URL.format(version=version), timeout=10)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        ru_lang = {}

    # Связываем ID предмета с русским и английским названиями
    id_to_ru = {}
    id_to_en = {}
    for item in raw_items:
        item_id = item["id"]
        raw_name = item["name"]
        en_name = item.get("displayName", raw_name)
        ru_name = (
            ru_lang.get(f"block.minecraft.{raw_name}")
            or ru_lang.get(f"item.minecraft.{raw_name}")
            or en_name
        )
        id_to_ru[item_id] = ru_name
        id_to_en[item_id] = en_name

    # Запоминаем, какие предметы вообще можно скрафтить (для подсказок по материалам)
    craftable_names = set()
    for result_id_str in raw_recipes:
        if result_id_str.isdigit():
            name = id_to_ru.get(int(result_id_str))
            if name:
                craftable_names.add(name.lower())

    base_sources = load_base_sources(base_recipes_file)
    converted = {}

    notify(f"Обрабатываю рецепты ({version})...")
    for result_id_str, recipe_list in raw_recipes.items():
        if not result_id_str.isdigit() or not recipe_list:
            continue

        result_id = int(result_id_str)
        if result_id not in id_to_ru:
            continue

        recipe = recipe_list[0]
        result_count = recipe.get("result", {}).get("count", 1)

        ingredients_count = {}
        grid = []

        if "inShape" in recipe:
            for row in recipe["inShape"]:
                grid_row = []
                for slot in row:
                    ing_id = extract_item_id(slot)
                    if ing_id is None or ing_id < 0:
                        grid_row.append("")
                    else:
                        ing_name = id_to_ru.get(ing_id, f"ID:{ing_id}")
                        grid_row.append(ing_name)
                        ingredients_count[ing_name] = (
                            ingredients_count.get(ing_name, 0) + 1
                        )
                grid.append(grid_row)
        elif "ingredients" in recipe:
            flat = []
            for slot in recipe["ingredients"]:
                ing_id = extract_item_id(slot)
                if ing_id is None or ing_id < 0:
                    continue
                ing_name = id_to_ru.get(ing_id, f"ID:{ing_id}")
                flat.append(ing_name)
                ingredients_count[ing_name] = ingredients_count.get(ing_name, 0) + 1
            grid = [flat[i : i + 3] for i in range(0, len(flat), 3)]

        if not ingredients_count:
            continue

        sources = {}
        for ing_name in ingredients_count:
            low_name = ing_name.lower()
            if low_name in base_sources:
                sources[ing_name] = base_sources[low_name]
            elif low_name in craftable_names:
                sources[ing_name] = "Можно скрафтить (введите это название в поиск)."
            else:
                sources[ing_name] = (
                    "Добывается в мире, переплавляется в печи или находится в структурах."
                )

        display_name = id_to_ru[result_id]
        en_name = id_to_en[result_id]

        converted[display_name.lower()] = {
            "name": display_name,
            "en_name": en_name,
            "result_count": result_count,
            "grid": grid,
            "ingredients": ingredients_count,
            "sources": sources,
        }

    versions_dir = Path(versions_dir)
    versions_dir.mkdir(parents=True, exist_ok=True)
    target_file = versions_dir / f"{version}.json"

    with open(target_file, "w", encoding="utf-8") as file:
        json.dump(converted, file, ensure_ascii=False, indent=2)

    return target_file, len(converted), bool(ru_lang)