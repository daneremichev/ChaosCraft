from chaoscraft.domain.models import Item

# Maps the game's "Item Class:" name (e.g. "Body Armours") to the base-type tag
# used by the UI (e.g. "body_armour").
ITEM_CLASS_TO_TAG = {
    "Amulets": "amulet",
    "Rings": "ring",
    "Belts": "belt",
    "Claws": "claw",
    "Daggers": "dagger",
    "Wands": "wand",
    "One Hand Swords": "sword",
    "Two Hand Swords": "sword",
    "One Hand Axes": "axe",
    "Two Hand Axes": "axe",
    "One Hand Maces": "mace",
    "Two Hand Maces": "mace",
    "Bows": "bow",
    "Staves": "staff",
    "Quivers": "quiver",
    "Gloves": "gloves",
    "Boots": "boots",
    "Body Armours": "body_armour",
    "Helmets": "helmet",
    "Shields": "shield",
    "Sceptres": "sceptre",
    "Waystones": "waystone",
    "Quarterstaves": "warstaff",
    "Spears": "spear",
    "Crossbows": "crossbow",
    "Foci": "focus",
    "Flails": "flail",
    "Traps": "trap",
    "Talismans": "talisman",
}


def item_class_to_tag(item_class: str) -> str | None:
    """Maps a game item-class name to the UI base-type tag, or None if unknown."""
    return ITEM_CLASS_TO_TAG.get(item_class.strip())


def parse_item_text(raw: str) -> Item:
    """
    Парсит текст предмета PoE2, скопированный через Ctrl+C.
    """
    if "Rarity:" not in raw:
        raise ValueError("Not a PoE2 item: missing 'Rarity:' header")

    sections = raw.split("--------")
    header = sections[0].strip().split("\n")

    rarity = ""
    item_class = ""
    for line in header:
        if line.startswith("Rarity:"):
            rarity = line.replace("Rarity:", "").strip()
        elif line.startswith("Item Class:"):
            item_class = line.replace("Item Class:", "").strip()

    # Извлекаем имя и базовый тип
    name_lines = [
        line.strip() for line in header
        if line.strip() and not line.startswith("Rarity:") and not line.startswith("Item Class:")
    ]
    name = name_lines[0] if len(name_lines) > 0 else ""
    base_type = name_lines[1] if len(name_lines) > 1 else name

    # Извлекаем item level и тип защиты (Armour/Evasion/Energy Shield) из секций
    item_level = None
    has_armour = False
    has_evasion = False
    has_energy_shield = False
    for section in sections[1:]:
        for line in section.strip().split("\n"):
            line = line.strip()
            if line.startswith("Item Level:"):
                try:
                    item_level = int(line.replace("Item Level:", "").strip())
                except ValueError:
                    pass
            elif line.startswith("Armour:"):
                has_armour = True
            elif line.startswith("Evasion Rating:"):
                has_evasion = True
            elif line.startswith("Energy Shield:"):
                has_energy_shield = True

    components: set[str] = set()
    if has_armour:
        components.add("str")
    if has_evasion:
        components.add("dex")
    if has_energy_shield:
        components.add("int")
    defence_components = frozenset(components)

    affixes: list[str] = []
    fractured_affixes: list[str] = []
    current_affix: list[str] | None = None
    current_type: str | None = None

    for section in sections[1:]:
        lines = section.strip().split("\n")
        for line in lines:
            line = line.strip()
            if not line:
                continue
            if line in ("Fractured Item", "Corrupted", "Mirrored"):
                continue

            # Строки-маркеры модов: "{ [Тип] Modifier "Имя" (Tier: N) — теги }"
            if line.startswith("{") and "Modifier" in line:
                # Сохраняем предыдущий мод (обычный или фрактурный)
                if current_affix:
                    if current_type == 'explicit':
                        affixes.append("\n".join(current_affix))
                    elif current_type == 'fractured':
                        fractured_affixes.append("\n".join(current_affix))

                if "Fractured" in line:
                    current_affix = []
                    current_type = 'fractured'
                elif any(k in line for k in ("Implicit", "Crafted", "Enchant", "Synthesised")):
                    current_affix = None
                    current_type = None
                else:
                    # Обычный префикс/суффикс (в т.ч. "Desecrated Prefix Modifier")
                    current_affix = []
                    current_type = 'explicit'
                continue

            # Тело аффикса
            if current_affix is not None:
                if line.endswith("(rune)"):
                    continue  # Пропускаем руны
                current_affix.append(line)

    # Сохраняем последний аффикс
    if current_affix:
        if current_type == 'explicit':
            affixes.append("\n".join(current_affix))
        elif current_type == 'fractured':
            fractured_affixes.append("\n".join(current_affix))

    # Если предмет Rare/Magic, но аффиксов нет — значит выключено расширенное описание
    if rarity in ("Rare", "Magic") and not affixes and not fractured_affixes:
        raise ValueError("No explicit affixes found. Ensure 'Show Advanced Item Description' is enabled.")

    return Item(
        name=name,
        base_type=base_type,
        rarity=rarity,
        affixes=tuple(affixes),
        fractured_affixes=tuple(fractured_affixes),
        item_class=item_class,
        item_level=item_level,
        defence_components=defence_components,
    )
