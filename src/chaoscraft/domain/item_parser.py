from chaoscraft.domain.models import Item


def parse_item_text(raw: str) -> Item:
    """
    Парсит текст предмета PoE2, скопированный через Ctrl+C.
    """
    if "Rarity:" not in raw:
        raise ValueError("Not a PoE2 item: missing 'Rarity:' header")

    sections = raw.split("--------")
    header = sections[0].strip().split("\n")

    rarity = ""
    for line in header:
        if line.startswith("Rarity:"):
            rarity = line.replace("Rarity:", "").strip()

    # Извлекаем имя и базовый тип
    name_lines = [
        line.strip() for line in header
        if line.strip() and not line.startswith("Rarity:") and not line.startswith("Item Class:")
    ]
    name = name_lines[0] if len(name_lines) > 0 else ""
    base_type = name_lines[1] if len(name_lines) > 1 else name

    affixes = []
    fractured_affixes = []
    current_affix = None
    current_type = None

    for section in sections[1:]:
        lines = section.strip().split("\n")
        for line in lines:
            line = line.strip()
            if not line:
                continue
            if line == "Fractured Item":
                continue
            # Обработка фрактурных модов (они не входят в обычные affixes)
            if line.startswith("{ Fractured"):
                if current_affix and current_type == 'explicit':
                    affixes.append("\n".join(current_affix))
                current_affix = []
                current_type = 'fractured'
                continue

            # Пропуск имплиситов, крафтов, энчантов и т.д.
            if line.startswith(("{ Implicit", "{ Crafted", "{ Enchant", "{ Synthesised")):
                if current_affix and current_type == 'explicit':
                    affixes.append("\n".join(current_affix))
                current_affix = None
                current_type = None
                continue

            # Начало обычного аффикса
            if line.startswith(("{ Prefix Modifier", "{ Suffix Modifier")):
                if current_affix and current_type == 'explicit':
                    affixes.append("\n".join(current_affix))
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
    if rarity in ("Rare", "Magic") and not affixes:
        raise ValueError("No explicit affixes found. Ensure 'Show Advanced Item Description' is enabled.")

    return Item(
        name=name,
        base_type=base_type,
        rarity=rarity,
        affixes=tuple(affixes),
        fractured_affixes=tuple(fractured_affixes)
    )