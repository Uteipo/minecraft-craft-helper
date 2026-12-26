import json
import os
import re
import tempfile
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

# Регулярка пропускает только чистые релизы (например: 1.21, 1.21.4, 26.1) и отсекает снапшоты (24w14a)
RELEASE_VERSION_RE = re.compile(r"^\d+\.\d+(?:\.\d+)?$")
_RECIPE_HINT_RE = re.compile(r"\s*\([^)]*расположени[^)]*\)", re.IGNORECASE)


def normalize_text(text):
    cleaned = text.lower().replace("ё", "е")
    cleaned = re.sub(r"[^a-zа-я0-9\s]+", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def write_json_atomic(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.stem}_",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            json.dump(data, tmp_file, ensure_ascii=False, indent=2)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path is not None:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass
        raise


def fetch_json(url, timeout=15):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "MinecraftCraftHelper/1.0"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def version_sort_key(version):
    parts = [int(part) for part in version.split(".")]
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def fetch_java_versions():
    data_paths = fetch_json(DATA_PATHS_URL)
    if not isinstance(data_paths, dict):
        raise ValueError("Некорректный формат dataPaths.json.")

    pc_versions = data_paths.get("pc", {})
    if not isinstance(pc_versions, dict):
        raise ValueError("Некорректный раздел 'pc' в dataPaths.json.")

    valid_versions = [
        ver
        for ver, info in pc_versions.items()
        if isinstance(ver, str)
        and RELEASE_VERSION_RE.match(ver)
        and isinstance(info, dict)
        and "items" in info
        and "recipes" in info
    ]
    valid_versions.sort(key=version_sort_key, reverse=True)
    return valid_versions


def _clean_source_tip(tip):
    cleaned = _RECIPE_HINT_RE.sub("", tip).strip()
    cleaned = re.sub(r"\s+\.", ".", cleaned)
    if cleaned and tip.rstrip().endswith(".") and not cleaned.endswith("."):
        cleaned += "."
    return cleaned or tip


def load_base_sources(base_recipes_file):
    """Забирает готовые общие подсказки 'где взять' из локального recipes.json."""
    sources_map = {}
    base_path = Path(base_recipes_file)
    if not base_path.exists():
        return sources_map

    try:
        with open(base_path, "r", encoding="utf-8") as file:
            base_data = json.load(file)
        if not isinstance(base_data, dict):
            return sources_map
        for recipe in base_data.values():
            if not isinstance(recipe, dict):
                continue
            sources = recipe.get("sources", {})
            if not isinstance(sources, dict):
                continue
            for item_name, tip in sources.items():
                if isinstance(item_name, str) and isinstance(tip, str):
                    # Берём первое (наиболее подробное) описание и убираем подсказки про конкретную раскладку.
                    sources_map.setdefault(
                        normalize_text(item_name),
                        _clean_source_tip(tip),
                    )
    except (OSError, json.JSONDecodeError, ValueError):
        pass

    return sources_map


def _is_valid_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def extract_item_slot(slot):
    """Возвращает (item_id, metadata, count) из разных форматов слота minecraft-data."""
    if slot is None or isinstance(slot, bool):
        return None, None, 0

    if isinstance(slot, int):
        return (slot, None, 1) if slot >= 0 else (None, None, 0)

    if isinstance(slot, dict):
        item_id = slot.get("id")
        if not _is_valid_int(item_id) or item_id < 0:
            return None, None, 0
        metadata = slot.get("metadata")
        if not _is_valid_int(metadata) or metadata < 0:
            metadata = None
        count = slot.get("count", 1)
        if not _is_valid_int(count) or count <= 0:
            count = 1
        return item_id, metadata, count

    if isinstance(slot, list) and slot:
        first = slot[0]
        if _is_valid_int(first):
            if first < 0:
                return None, None, 0
            metadata = (
                slot[1]
                if len(slot) > 1 and _is_valid_int(slot[1]) and slot[1] >= 0
                else None
            )
            return first, metadata, 1
        return extract_item_slot(first)

    return None, None, 0


def extract_item_id(slot):
    """Достаёт числовой ID предмета из разных форматов слота в minecraft-data."""
    return extract_item_slot(slot)[0]


def _lookup_lang_name(ru_lang, raw_name, fallback):
    return (
        ru_lang.get(f"block.minecraft.{raw_name}")
        or ru_lang.get(f"item.minecraft.{raw_name}")
        or ru_lang.get(f"tile.{raw_name}.name")
        or ru_lang.get(f"item.{raw_name}.name")
        or fallback
    )


def _build_item_maps(raw_items, ru_lang):
    id_to_ru = {}
    id_to_en = {}
    id_to_raw = {}
    id_meta_to_ru = {}
    id_meta_to_en = {}

    for item in raw_items:
        if not isinstance(item, dict):
            continue
        item_id = item.get("id")
        raw_name = item.get("name")
        if not _is_valid_int(item_id) or not isinstance(raw_name, str):
            continue

        en_name = item.get("displayName") or raw_name
        ru_name = _lookup_lang_name(ru_lang, raw_name, en_name)
        id_to_ru[item_id] = ru_name
        id_to_en[item_id] = en_name
        id_to_raw[item_id] = raw_name

        variations = item.get("variations")
        if isinstance(variations, list):
            for variation in variations:
                if not isinstance(variation, dict):
                    continue
                meta = variation.get("metadata")
                if not _is_valid_int(meta) or meta < 0:
                    continue
                var_en = variation.get("displayName") or en_name
                if var_en == en_name:
                    var_ru = ru_name
                else:
                    var_ru = var_en
                id_meta_to_ru[(item_id, meta)] = var_ru
                id_meta_to_en[(item_id, meta)] = var_en

    return id_to_ru, id_to_en, id_to_raw, id_meta_to_ru, id_meta_to_en


def _resolve_names(item_id, meta, id_to_ru, id_to_en, id_meta_to_ru, id_meta_to_en):
    if meta is not None and (item_id, meta) in id_meta_to_ru:
        return id_meta_to_ru[(item_id, meta)], id_meta_to_en[(item_id, meta)]
    if item_id in id_to_ru:
        return id_to_ru[item_id], id_to_en[item_id]
    fallback = f"ID:{item_id}"
    return fallback, fallback


_WOOD_RANK = [
    "oak",
    "spruce",
    "birch",
    "jungle",
    "acacia",
    "dark_oak",
    "mangrove",
    "cherry",
    "pale_oak",
    "bamboo",
    "crimson",
    "warped",
]

_COLOR_PREFIXES = (
    "white_",
    "orange_",
    "magenta_",
    "light_blue_",
    "yellow_",
    "lime_",
    "pink_",
    "gray_",
    "light_gray_",
    "cyan_",
    "purple_",
    "blue_",
    "brown_",
    "green_",
    "red_",
    "black_",
)


def _ingredient_penalty(raw_name):
    if not raw_name:
        return 0
    penalty = 0
    if raw_name.startswith("stripped_"):
        penalty += 25
    if raw_name.endswith(("_wood", "_hyphae")):
        penalty += 18
    elif raw_name.endswith("_stem"):
        penalty += 10
    if raw_name.startswith("waxed_"):
        penalty += 30
    if raw_name == "cobbled_deepslate":
        penalty += 20
    elif raw_name == "blackstone":
        penalty += 25
    elif raw_name == "charcoal":
        penalty += 12
    elif raw_name in ("brown_egg", "blue_egg"):
        penalty += 10
    elif raw_name.startswith(("chiseled_",)) or raw_name.endswith("_pillar"):
        penalty += 8

    for rank, wood in enumerate(_WOOD_RANK):
        if raw_name.startswith(f"{wood}_"):
            penalty += rank
            break

    if raw_name.endswith("_wool") and raw_name != "white_wool":
        penalty += 6
    return penalty


def _score_recipe_variant(result_raw, variant):
    raw_names = [
        cell for row in variant["grid_ids"] for cell in row if cell
    ]
    raw_set = set(raw_names)
    score = 0

    target_color = None
    for prefix in _COLOR_PREFIXES:
        if result_raw.startswith(prefix):
            target_color = prefix
            break

    for raw in raw_names:
        item_pen = _ingredient_penalty(raw)
        if target_color and raw.startswith(target_color):
            # Для цветного предмета его собственный цвет — лучший вариант.
            if raw.endswith("_wool"):
                item_pen -= 6
            score += item_pen - 15
        elif target_color and raw.endswith(("_bed", "_carpet", "_harness", "_wool")):
            # Избегаем «перекрасить чёрную кровать/ковёр» как рецепт по умолчанию.
            score += item_pen + 45
        else:
            score += item_pen

    if result_raw == "white_wool" and "string" in raw_set:
        score -= 40
    elif result_raw == "bed" and "wool" in raw_set:
        score -= 30
    elif result_raw == "netherite_ingot" and "netherite_scrap" in raw_set:
        score -= 40
    elif result_raw == "sugar" and "sugar_cane" in raw_set:
        score -= 30
    elif result_raw == "bone_meal" and "bone" in raw_set:
        score -= 30
    elif result_raw == "white_dye" and "bone_meal" in raw_set:
        score -= 30
    elif result_raw == "blue_dye" and "lapis_lazuli" in raw_set:
        score -= 30
    elif result_raw == "red_dye" and "poppy" in raw_set:
        score -= 30
    elif result_raw == "yellow_dye" and "dandelion" in raw_set:
        score -= 30
    elif result_raw == "black_dye" and "ink_sac" in raw_set:
        score -= 30
    elif result_raw == "stick" and "oak_planks" in raw_set:
        score -= 40
    elif result_raw in ("quartz_slab", "quartz_stairs") and "quartz_block" in raw_set:
        score -= 20
    elif result_raw in ("purpur_slab", "purpur_stairs") and "purpur_block" in raw_set:
        score -= 20
    elif result_raw.startswith("waxed_") and "honeycomb" in raw_set:
        score -= 10
    elif result_raw.startswith("mossy_") and "vine" in raw_set:
        score -= 5
    elif result_raw.endswith("_ingot") and any(r.endswith("_block") for r in raw_set):
        score -= 5

    # При равенстве предпочитаем более выгодный выход (например, 4 палки из досок > 1 из бамбука)
    return (score, -variant["result_count"], len(raw_names))


def _parse_recipe_variant(recipe, id_to_ru, id_to_en, id_to_raw, id_meta_to_ru, id_meta_to_en):
    if not isinstance(recipe, dict):
        return None, None

    result_info = recipe.get("result")
    result_meta = None
    result_count = 1
    if isinstance(result_info, dict):
        raw_meta = result_info.get("metadata")
        if _is_valid_int(raw_meta) and raw_meta >= 0:
            result_meta = raw_meta
        raw_count = result_info.get("count", 1)
        if _is_valid_int(raw_count) and raw_count > 0:
            result_count = raw_count

    ingredients_count = {}
    grid = []
    grid_ids = []

    if "inShape" in recipe and isinstance(recipe["inShape"], list):
        for row in recipe["inShape"]:
            if not isinstance(row, list):
                continue
            grid_row = []
            grid_id_row = []
            for slot in row:
                ing_id, ing_meta, ing_count = extract_item_slot(slot)
                if ing_id is None:
                    grid_row.append("")
                    grid_id_row.append("")
                else:
                    ing_name, _ = _resolve_names(
                        ing_id, ing_meta, id_to_ru, id_to_en, id_meta_to_ru, id_meta_to_en
                    )
                    grid_row.append(ing_name)
                    grid_id_row.append(id_to_raw.get(ing_id, ""))
                    ingredients_count[ing_name] = (
                        ingredients_count.get(ing_name, 0) + ing_count
                    )
            grid.append(grid_row)
            grid_ids.append(grid_id_row)
    elif "ingredients" in recipe and isinstance(recipe["ingredients"], list):
        flat = []
        flat_ids = []
        for slot in recipe["ingredients"]:
            ing_id, ing_meta, ing_count = extract_item_slot(slot)
            if ing_id is None:
                continue
            ing_name, _ = _resolve_names(
                ing_id, ing_meta, id_to_ru, id_to_en, id_meta_to_ru, id_meta_to_en
            )
            flat.append(ing_name)
            flat_ids.append(id_to_raw.get(ing_id, ""))
            ingredients_count[ing_name] = (
                ingredients_count.get(ing_name, 0) + ing_count
            )
        grid = [flat[i : i + 3] for i in range(0, len(flat), 3)]
        grid_ids = [flat_ids[i : i + 3] for i in range(0, len(flat_ids), 3)]

    if not ingredients_count:
        return None, None

    variant = {
        "result_count": result_count,
        "grid": grid,
        "grid_ids": grid_ids,
        "ingredients": ingredients_count,
    }
    return variant, result_meta


def download_version_recipes(version, versions_dir, base_recipes_file, on_status=None):
    if not isinstance(version, str) or not RELEASE_VERSION_RE.match(version):
        raise ValueError(f"Недопустимый формат версии Java: {version!r}")

    def notify(text):
        if on_status:
            on_status(text)

    notify(f"Ищу файлы для Java {version}...")
    data_paths = fetch_json(DATA_PATHS_URL)
    if not isinstance(data_paths, dict):
        raise ValueError("Некорректный формат dataPaths.json.")
    pc_info = data_paths.get("pc", {}).get(version)

    if not isinstance(pc_info, dict) or "items" not in pc_info or "recipes" not in pc_info:
        raise ValueError(f"В базе minecraft-data нет рецептов для версии {version}.")

    notify(f"Скачиваю список предметов ({version})...")
    items_url = f"{MC_DATA_BASE}/{pc_info['items']}/items.json"
    raw_items = fetch_json(items_url)
    if not isinstance(raw_items, list):
        raise ValueError(f"Некорректный формат items.json для версии {version}.")

    notify(f"Скачиваю рецепты ({version})...")
    recipes_url = f"{MC_DATA_BASE}/{pc_info['recipes']}/recipes.json"
    raw_recipes = fetch_json(recipes_url)
    if not isinstance(raw_recipes, dict):
        raise ValueError(f"Некорректный формат recipes.json для версии {version}.")

    notify(f"Пробую загрузить русский перевод ({version})...")
    try:
        ru_lang = fetch_json(RU_LANG_URL.format(version=version), timeout=10)
        if not isinstance(ru_lang, dict):
            ru_lang = {}
    except (urllib.error.URLError, OSError, json.JSONDecodeError, UnicodeDecodeError):
        ru_lang = {}

    id_to_ru, id_to_en, id_to_raw, id_meta_to_ru, id_meta_to_en = _build_item_maps(
        raw_items, ru_lang
    )
    base_sources = load_base_sources(base_recipes_file)
    converted = {}

    notify(f"Обрабатываю рецепты ({version})...")
    for result_id_str, recipe_list in raw_recipes.items():
        if not result_id_str.isdigit() or not isinstance(recipe_list, list) or not recipe_list:
            continue

        result_id = int(result_id_str)
        if result_id not in id_to_ru:
            continue

        result_raw = id_to_raw.get(result_id, "")
        parsed_variants = []
        seen_signatures = set()
        best_result_meta = None

        for raw_recipe in recipe_list:
            variant, result_meta = _parse_recipe_variant(
                raw_recipe, id_to_ru, id_to_en, id_to_raw, id_meta_to_ru, id_meta_to_en
            )
            if variant is None:
                continue
            signature = (
                variant["result_count"],
                tuple(tuple(row) for row in variant["grid_ids"]),
            )
            if signature in seen_signatures:
                continue
            seen_signatures.add(signature)
            parsed_variants.append((variant, result_meta))

        if not parsed_variants:
            continue

        parsed_variants.sort(
            key=lambda pair: _score_recipe_variant(result_raw, pair[0])
        )
        best_variant, best_result_meta = parsed_variants[0]
        all_variants = [pair[0] for pair in parsed_variants[:16]]

        display_name, en_name = _resolve_names(
            result_id, best_result_meta, id_to_ru, id_to_en, id_meta_to_ru, id_meta_to_en
        )
        key = normalize_text(display_name) or normalize_text(en_name) or f"id {result_id}"
        if key in converted:
            alt_key = normalize_text(f"{display_name} {en_name}")
            if alt_key and alt_key not in converted:
                key = alt_key
            else:
                alt_key = f"{key} {result_id}"
                if alt_key in converted:
                    continue
                key = alt_key

        entry = {
            "name": display_name,
            "en_name": en_name,
            "raw_name": result_raw,
            "result_count": best_variant["result_count"],
            "grid": best_variant["grid"],
            "grid_ids": best_variant["grid_ids"],
            "ingredients": best_variant["ingredients"],
            "sources": {},
        }
        if len(all_variants) > 1:
            entry["variants"] = all_variants
        converted[key] = entry

    # Формируем множество реально добавленных рецептов, чтобы подсказка не вела в пустоту.
    craftable_keys = set(converted.keys())
    for item in converted.values():
        craftable_keys.add(normalize_text(item["name"]))

    def _tip_for(ing_name):
        norm_ing = normalize_text(ing_name)
        if norm_ing in base_sources:
            return base_sources[norm_ing]
        if norm_ing in craftable_keys:
            return "Можно скрафтить (введите это название в поиск)."
        return "Добывается в мире, переплавляется в печи или находится в структурах."

    for item in converted.values():
        item["sources"] = {
            ing_name: _tip_for(ing_name) for ing_name in item["ingredients"]
        }
        if "variants" in item:
            extra_tips = {}
            for variant in item["variants"]:
                for ing_name in variant["ingredients"]:
                    if ing_name not in item["sources"] and ing_name not in extra_tips:
                        extra_tips[ing_name] = _tip_for(ing_name)
            if extra_tips:
                item["alt_sources"] = extra_tips

    target_file = Path(versions_dir) / f"{version}.json"
    write_json_atomic(target_file, converted)

    return target_file, len(converted), bool(ru_lang)
