"""
find_murray_in_bio.py
Находит запись Мэтта Мюррея (#2 вратарь Dallas Stars) в exhibitionplayerbiotable
и возвращает точные байтовые смещения artid и hasportrait в chunk185_orig.bin.
"""

with open(r'E:/NHL24PC/tools/chunk185_orig.bin', 'rb') as f:
    data = f.read()

# Схема: artid bit 513 (16 bits), hasportrait bit 586 (1 bit)
# Record size: 178 bytes
RECORD_SZ  = 178
ARTID_BIT  = 513
PORT_BIT   = 586

# Данные таблицы начинаются после XML схемы.
# Ищем маркер конца XML-схемы (<records>)
start = data.find(b'exhibitionplayerbiotable')
rec_start = data.find(b'<records>', start)
if rec_start == -1:
    # Иногда без тега — просто после </fields>
    rec_start = data.find(b'</fields>', start)
    if rec_start != -1:
        rec_start += len(b'</fields>')
        # Пропускаем whitespace и XML padding
        while rec_start < len(data) and data[rec_start] in (0x0A, 0x0D, 0x20, 0x09):
            rec_start += 1
print(f'XML schema end / records start search: {rec_start}')

# В формате Frostbite (DB3/FROSTBITE DB) после XML схемы идут бинарные записи.
# Каждая запись = 178 байт.
# game_id (bits 0-15) = player ID (16 bits, BE)
# artid (bits 513-528) — читаем из bytes.
# hasportrait (bit 586)

# Нам нужен game_id Мэтта Мюррея.
# Dallas Stars goalie #2 — проверяем все записи на team code DAL.
# В НХЛ 24 player ID для Мюррея неизвестен заранее — 
# вместо этого сканируем все 178-байтные записи с Dallas+goalie паттерном.

# Попробуем другой подход: найти бинарный раздел таблицы по маркеру 'records'

rec_marker = data.find(b'\x00records\x00', start)
print(f'records marker: {rec_marker}')

rec_marker2 = data.find(b'records', rec_start if rec_start > 0 else 0)
print(f'records text: {rec_marker2}')

# Если схема найдена @ 972903, данные могут начинаться намного позже.
# Поищем offset где идут плотные 178-байтные блоки.
# game_id = первые 2 байта записи = ID игрока (обычно малое целое число).
# Для игроков NHL ID обычно в диапазоне 1-30000.

# Ищем тег или hex маркер начала данных
table_data_offset = -1
for marker in [b'<records>', b'<record>', b'\x00\x00\x00\x01']:
    idx = data.find(marker, start + 1000)  # после схемы
    if idx != -1:
        print(f'Possible data start at {idx}: {data[idx:idx+8].hex()}')
        break

# Прямой scan: ищем последовательность 178-байт записей после xml
# Определяем приблизительный конец XML схемы
xml_end_markers = [b'</table>', b'</schema>', b'</DB>']
xml_end = len(data)
for m in xml_end_markers:
    idx = data.find(m, start)
    if idx != -1 and idx < xml_end:
        xml_end = idx + len(m)
print(f'XML ends at: {xml_end}')
print(f'Data after XML (first 32 bytes): {data[xml_end:xml_end+32].hex()}')
