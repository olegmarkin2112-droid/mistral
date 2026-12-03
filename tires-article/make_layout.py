# -*- coding: utf-8 -*-
"""Вёрстка статьи «Старые шины — ценный ресурс» в стиле журнала «Автомобильные дороги».

Стиль повторяет пример (Полосы 24–27, № 12 | 2026): тёмная титульная полоса
с фото и крупным заголовком Unbounded, лид курсивом Noto Serif, три колонки
Lato 9/12.4 с выключкой по формату и переносами, светлая полоса продолжения
с инфографической панелью. Акцентный цвет — зелёный (выбран самостоятельно).
"""
import pymupdf, pyphen, re

W, H = 595.276, 822.047
ACCENT = (0x1f/255, 0xa3/255, 0x4a/255)
DARK   = (0x00/255, 0x00/255, 0x19/255)
LIGHT  = (0xe3/255, 0xf1/255, 0xe7/255)
WHITE  = (1, 1, 1)
BLACK  = (0, 0, 0)
GRAY   = (0x58/255, 0x59/255, 0x5b/255)

FD = "fonts/"
FONTS = {
    "lato":     FD+"Lato-Regular.ttf",
    "latob":    FD+"Lato-Bold.ttf",
    "latobi":   FD+"Lato-BoldItalic.ttf",
    "latom":    FD+"Lato-Medium.ttf",
    "unil":     FD+"Unbounded-Light.ttf",
    "unim":     FD+"Unbounded-Medium.ttf",
    "unisb":    FD+"Unbounded-SemiBold.ttf",
    "unib":     FD+"Unbounded-Bold.ttf",
    "serifi":   FD+"NotoSerif-Italic400.ttf",
}
MEAS = {k: pymupdf.Font(fontfile=v) for k, v in FONTS.items()}
hyph = pyphen.Pyphen(lang="ru_RU")
SPACE9 = MEAS["lato"].text_length(" ", 9)
HYPH9 = MEAS["lato"].text_length("-", 9)

def fnt(bold):
    return MEAS["latob" if bold else "lato"]

def ulen(text, bold):
    return fnt(bold).text_length(text, 9)

def frag_parts(word, bold, color=None):
    """Разбиение слова на фрагменты для переносов (pyphen, ru_RU)."""
    PUNCT = "«»“”()—–…,.;:!?\"'"
    lead = trail = ""
    core = word
    while core and core[0] in PUNCT:
        lead += core[0]; core = core[1:]
    while core and core[-1] in PUNCT:
        trail = core[-1] + trail; core = core[:-1]
    if len(core) < 5 or not re.search(r"[А-Яа-яЁёA-Za-z]", core):
        return [(word, bold, color)]
    parts = hyph.inserted(core, hyphen="·").split("·")
    if len(parts) < 2:
        return [(word, bold, color)]
    if len(parts[-1]) < 2:
        parts[-2] += parts[-1]; parts.pop()
    if len(parts[0]) < 2:
        parts[1] = parts[0] + parts[1]; parts.pop(0)
    if len(parts) < 2:
        return [(word, bold, color)]
    frags = []
    for i, p in enumerate(parts):
        t = (lead + p) if i == 0 else p
        if i == len(parts) - 1:
            t += trail
        frags.append((t, bold, color))
    return frags

def compose(para_segs, width, indent=9):
    """Пословный набор строки; дефис ставится только при переносе на новую строку.
    Возвращает список строк; строка = (юниты[(text, bold)], natural_width, gaps)."""
    NOSPACE_BEFORE = ".,;:!?…»)]”"
    words = []
    for seg_text, bold, scolor in para_segs:
        for w in seg_text.split(" "):
            if w:
                words.append((w, bold, scolor))
    lines, cur, cur_w, gaps = [], [], 0.0, 0
    first = True
    i = 0
    while i < len(words):
        word, bold, wcolor = words[i]
        units = frag_parts(word, bold, wcolor)
        ww = sum(ulen(t, b) for t, b, c in units)
        if cur:
            sp = 0 if word[0] in NOSPACE_BEFORE else SPACE9
        else:
            sp = indent if first else 0
        if cur_w + sp + ww <= width:
            if sp:
                cur.append((" ", False, None)); cur_w += sp; gaps += 1
            cur.extend(units); cur_w += ww
            first = False
            i += 1
            continue
        # перенос слова
        remaining = width - cur_w - sp
        acc, best = 0.0, 0
        widths = [ulen(t, b) for t, b, c in units]
        for k in range(1, len(units)):
            if len(units[k-1][0].rstrip("«»()")) >= 2 and acc + widths[k-1] + HYPH9 <= remaining:
                acc += widths[k-1]; best = k
            else:
                break
        if best and cur:
            head = [(t + ("-" if j == best-1 else ""), b, c) for j, (t, b, c) in enumerate(units[:best])]
            tail = list(units[best:])
            if sp:
                cur.append((" ", False, None)); cur_w += sp; gaps += 1
            cur.extend(head)
            lines.append((cur, cur_w + acc + HYPH9, gaps))
            cur, cur_w, gaps = tail, sum(widths[best:]), 0
            first = False
            i += 1
            continue
        if cur:
            lines.append((cur, cur_w, gaps))
            cur, cur_w, gaps = [], 0.0, 0
            continue
        # слово шире колонки
        acc, take = 0.0, 0
        widths = [ulen(t, b) for t, b, c in units]
        for k in range(1, len(units)):
            if acc + widths[k-1] + HYPH9 <= width:
                acc += widths[k-1]; take = k
            else:
                break
        if take:
            head = [(t + ("-" if j == take-1 else ""), b, c) for j, (t, b, c) in enumerate(units[:take])]
            tail = units[take:]
            lines.append((head, acc + HYPH9, 0))
            words[i] = ("".join(t for t, b, c in tail), bold, wcolor)
            continue
        lines.append((units, ww, 0))
        i += 1
    if cur:
        lines.append((cur, cur_w, gaps))
    return lines

class Col:
    def __init__(self, page, x, y_top, y_bottom, color, width=150, leading=12.4):
        self.page, self.x, self.y0, self.y1 = page, x, y_top, y_bottom
        self.color, self.width, self.leading = color, width, leading
        self.y = y_top
    def room(self):
        return int((self.y1 - self.y - 9.6) // self.leading) + 1 if self.y1 - self.y >= 9.6 else 0
    def put(self, line, gaps, natural, last_of_par):
        """Рисует одну строку; возвращает True, если строка поместилась."""
        if self.y + 9.6 > self.y1:
            return False
        base = self.y + 9.6
        units = [(t, b, c) for t, b, c in line if t != " "]
        spaces = [j for j, (t, b, c) in enumerate(line) if t == " "]
        if gaps and len(spaces) == gaps and not last_of_par:
            extra = min((self.width - natural) / gaps, 2.6) if gaps else 0
        else:
            extra = 0
        cx = self.x
        for j, (t, b, c) in enumerate(line):
            if t == " ":
                cx += SPACE9 + extra
                continue
            self.page.insert_text((cx, base), t, fontname="latob" if b else "lato",
                                  fontsize=9, color=c if c else self.color)
            cx += ulen(t, b)
        self.y += self.leading
        return True

def put_paras(cols, paras, color=None):
    for pi, segs in enumerate(paras):
        lines = compose(segs, 150)
        li = 0
        while li < len(lines):
            col = next((c for c in cols if c.room() > 0), None)
            if col is None:
                raise RuntimeError("ТЕКСТ НЕ ПОМЕЩАЕТСЯ: абзац %d, строка %d" % (pi, li))
            units, natural, gaps = lines[li]
            ok = col.put(units, gaps, natural, last_of_par=(li == len(lines)-1))
            if not ok:
                raise RuntimeError("колонка не приняла строку (абзац %d)" % pi)
            li += 1

def _split(segs, marker, bold, color):
    ns = []
    for t, bo, co in segs:
        if bo or co is not None:
            ns.append((t, bo, co)); continue
        parts = t.split(marker)
        for k, p in enumerate(parts):
            if p:
                ns.append((p, False, None))
            if k < len(parts) - 1:
                ns.append((marker, bold, color))
    return ns

def para(text, bolds=(), accents=()):
    segs = [(text, False, None)]
    for b in bolds:
        segs = _split(segs, b, True, None)
    for a in accents:
        segs = _split(segs, a, True, ACCENT)
    return segs

def spaced(s):
    return "  ".join(list(s.replace(" ", "@"))).replace("@", "     ")

def footer(page, dark, num):
    c1 = WHITE if dark else GRAY
    cn = ACCENT if dark else BLACK
    page.insert_text((45, 795.5), "Автомобильные дороги", fontname="lato", fontsize=7, color=c1)
    page.insert_text((508, 795.5), "№ 12 | 2026", fontname="lato", fontsize=7, color=c1)
    t = str(num)
    w = MEAS["unisb"].text_length(t, 8)
    page.insert_text((297.6 - w/2, 795.5), t, fontname="unisb", fontsize=8, color=cn)

def rubric(page, dark):
    t = spaced("ПРОФИЛАКТИКА И ЗАЩИТА")
    w = MEAS["unil"].text_length(t, 10)
    page.insert_text(((W - w)/2, 33), t, fontname="unil", fontsize=10,
                     color=ACCENT if dark else BLACK)

# ------------------------------------------------------------------ текст
P1 = para("Если осенью проехать по любому российскому городу в сезон «переобувки», у шиномонтажей "
          "можно увидеть привычную картину — горы покрышек. Еще недавно их дальнейшая судьба была "
          "незавидной: свалка, овраг за городом, иногда нелегальное сжигание. Но к 2026 году "
          "ситуация изменилась. Старая шина перестает быть «черной пленкой» на обочине и "
          "превращается в сырье — резиновую крошку для детских площадок, модификатор для асфальта, "
          "сорбент или даже жидкое топливо.")
P2 = para("О том, что сдвиг произошел, говорят цифры. За последние десять лет мощности по переработке "
          "шин в России выросли более чем в пять раз. Если в 2014-м, по данным ассоциации «Шиноэкология», "
          "на переработку попадало не более 10% изношенных шин — около 100 тысяч тонн, то к "
          "концу 2025-го совокупная мощность предприятий в реестре утилизаторов достигла 525 тысяч "
          "тонн в год. В реестр включены 24 предприятия, и их число продолжает расти: по данным на "
          "середину 2026 года, РЭО уже подтвердил информацию о 28 предприятиях с суммарной "
          "мощностью 575 тысяч тонн.",
          bolds=("24 предприятия",),
          accents=("более чем в пять раз", "525 тысяч тонн", "575 тысяч тонн"))
P3 = para("Лидером с огромным отрывом остается Центральный федеральный округ: здесь образуется около "
          "233,8 тысячи тонн изношенных шин в год, а установленные мощности достигают 311,2 тысячи "
          "тонн. Уровень утилизации — 92%. Близость к Москве и Подмосковью обеспечивает и огромный "
          "объем образования отходов, и платежеспособный спрос на продукцию переработки — от крошки "
          "для спортивных площадок до модификаторов для дорожного строительства.",
          bolds=("233,8 тысячи тонн", "311,2 тысячи тонн"), accents=("92%",))
P4 = para("Шина — тяжелый и объемный отход, перевозить ее на тысячи километров нерентабельно, поэтому "
          "региональные кейсы заслуживают особого внимания. Одна из крупнейших хабаровских компаний "
          "вложила около 100 млн рублей в переработку шин карьерных машин и БелАЗов — первое "
          "подобное производство на Дальнем Востоке. До сих пор шины большегрузов здесь просто "
          "некуда было девать в промышленных масштабах. Предприятие специально спроектировало и "
          "изготовило станок, способный работать с покрышками практически любого диаметра. "
          "Резиновая крошка различных фракций уходит на покрытия детских и спортивных площадок, "
          "беговые дорожки, а часть мелкой фракции экспортируется в Китай, где из нее делают "
          "защитные брызговики. Проект получил сопровождение краевого Агентства привлечения "
          "инвестиций по принципу одного окна; в планах — переработка легковых шин и производство "
          "металлической крошки для пескоструйных аппаратов.",
          bolds=("первое подобное производство на Дальнем Востоке",),
          accents=("около 100 млн рублей",))
P5 = para("Пока одни регионы строят заводы, другие учат жителей правильно обращаться с отходами. "
          "В Екатеринбурге с 20 июня 2026 года работает мобильный пункт приема шин: за несколько "
          "месяцев жители сдали более 8,5 тонны — свыше 200 комплектов. Это может показаться "
          "мелочью, но такие акции формируют привычку: шину не выбрасывают в контейнер для бытовых "
          "отходов (покрышки относятся к IV классу опасности), а несут в специальный пункт. Без "
          "этой культуры сбора даже самые мощные заводы останутся без сырья.",
          accents=("более 8,5 тонны", "свыше 200 комплектов", "IV классу опасности"))
P6 = para("Главный вопрос любой переработки — не «как собрать», а «кому продать». В европейской части "
          "страны все более значимым становится модификация битума. Ежегодно в России производится "
          "около 7,8 млн тонн дорожного битума, из них немодифицированного — около 6 млн тонн. "
          "Потенциальная потребность в резиновой крошке при 10-процентном добавлении — до 600 тысяч "
          "тонн в год. Постановление Правительства № 2330-р обязывает при строительстве и "
          "реконструкции дорог использовать модификаторы на основе резиновой крошки, если источник "
          "сырья находится не далее 30 км от участка. Это правило создает стимул размещать мощности "
          "там, где идет дорожное строительство, — и объясняет, почему в Центральном округе "
          "утилизация достигла 92%.",
          bolds=("7,8 млн тонн",),
          accents=("до 600 тысяч тонн в год", "не далее 30 км"))
P7 = para("Одна из проблем — «серая» утилизация: часть шин перерабатывается нелегально, без "
          "соблюдения экологических норм. Диалог между производителями шин и утилизаторами, "
          "который активно развивается в 2026 году, призван вытеснить «серый» сектор и выстроить "
          "прозрачные цепочки. Россия сделала серьезный шаг: мощности выросли, реестр утилизаторов "
          "существует, крупные региональные проекты запущены. Хабаровские большегрузные шины, "
          "екатеринбургский мобильный пункт, подмосковные заводы — модели, которые могут и должны "
          "тиражироваться.")

LEAD = ("За десять лет мощности по переработке старых шин в России выросли в пять раз: покрышка "
        "превратилась из мусора в концентрат каучука, металла и текстиля, который возвращается в "
        "экономику. В Красноярске за два часа жители сдают 11 тонн шин, в Курске работают семь "
        "площадок бесплатного приема, а в Тольятти из изношенных покрышек выпускают каучук, "
        "идентичный первичному.")

CARDS = [("×5", "рост мощностей\nпереработки за 10 лет"),
         ("575 тыс. т", "суммарная мощность\nв реестре РЭО"),
         ("28", "предприятий\nв реестре утилизаторов"),
         ("92%", "утилизация шин\nв Центральном округе"),
         ("600 тыс. т", "потенциал спроса\nна крошку для битума"),
         ("30 км", "максимальный радиус\nдоставки сырья")]

doc = pymupdf.open()
page = doc.new_page(width=W, height=H)
for k, v in FONTS.items():
    page.insert_font(fontname=k, fontfile=v)

# ============================ ПОЛОСА 1 (титульная, тёмная) ==================
page.draw_rect(pymupdf.Rect(0, 0, W, H), fill=DARK, color=None)
rubric(page, dark=True)
page.insert_image(pymupdf.Rect(45, 57, 550, 390), filename="tires_hero.jpg")
page.draw_rect(pymupdf.Rect(0, 57, W, 107), fill=DARK, color=None, fill_opacity=0.55)
page.draw_rect(pymupdf.Rect(0, 322, W, 391), fill=DARK, color=None, fill_opacity=0.75)

# стат-плашки на фото (крупные числа, как в примерах)
page.draw_rect(pymupdf.Rect(408, 236, 550, 322), radius=0.14, fill=ACCENT, color=None)
page.insert_text((426, 292), "×5", fontname="unib", fontsize=46, color=WHITE)
page.insert_text((426, 307), "рост мощностей", fontname="latom", fontsize=8.5, color=WHITE)
page.insert_text((426, 317), "переработки за 10 лет", fontname="latom", fontsize=8.5, color=WHITE)
page.draw_rect(pymupdf.Rect(248, 236, 392, 322), radius=0.14, fill=DARK, color=None, fill_opacity=0.82)
page.insert_text((264, 288), "575", fontname="unib", fontsize=40, color=WHITE)
page.insert_text((264, 305), "тыс. тонн — мощность", fontname="latom", fontsize=8.5, color=ACCENT)
page.insert_text((264, 315), "в реестре РЭО, 2026", fontname="latom", fontsize=8.5, color=ACCENT)

page.insert_text((45, 381), "СТАРЫЕ ШИНЫ —", fontname="unib", fontsize=40, color=WHITE)
page.insert_text((45, 432), "ЦЕННЫЙ РЕСУРС", fontname="unib", fontsize=40, color=ACCENT)
page.insert_text((45, 483), "ИЗ ОТХОДА — В ЭКОНОМИКУ", fontname="unil", fontsize=27, color=WHITE)

cx = 45
for label, name in (("Текст: ", "Ирина Камаева"), ("     Фото: ", "iStockphoto")):
    page.insert_text((cx, 524), label, fontname="latobi", fontsize=9, color=WHITE)
    cx += MEAS["latobi"].text_length(label, 9)
    page.insert_text((cx, 524), name, fontname="lato", fontsize=9, color=WHITE)
    cx += MEAS["lato"].text_length(name, 9)

# лид — выключка по ширине, 12/18
ly = 548
lines, cur = [], ""
for wd in LEAD.split(" "):
    t = (cur + " " + wd).strip()
    if MEAS["serifi"].text_length(t, 12) > 505 and cur:
        lines.append(cur); cur = wd
    else:
        cur = t
lines.append(cur)
for li, line in enumerate(lines):
    if li < len(lines) - 1:
        ws = line.split(" ")
        g = len(ws) - 1
        nat = MEAS["serifi"].text_length(line, 12)
        extra = (505 - nat) / g if g else 0
        cx = 45
        for wd in ws:
            page.insert_text((cx, ly), wd, fontname="serifi", fontsize=12, color=WHITE)
            cx += MEAS["serifi"].text_length(wd, 12) + MEAS["serifi"].text_length(" ", 12) + extra
    else:
        page.insert_text((45, ly), line, fontname="serifi", fontsize=12, color=WHITE)
    ly += 18

footer(page, dark=True, num=28)

# ============================ ПОЛОСА 2 (светлая) ============================
page = doc.new_page(width=W, height=H)
for k, v in FONTS.items():
    page.insert_font(fontname=k, fontfile=v)
page.draw_rect(pymupdf.Rect(0, 0, W, H), fill=LIGHT, color=None)
rubric(page, dark=False)

page.draw_rect(pymupdf.Rect(222, 56, 550, 262), fill=DARK, color=None)
page.insert_text((238, 78), spaced("ШИНА ВТОРОЙ ЖИЗНИ"), fontname="unim", fontsize=8, color=ACCENT)
for i, (num, label) in enumerate(CARDS):
    r, c = divmod(i, 2)
    x0 = 238 + c * 148
    y0 = 92 + r * 56
    hot = i in (0, 3)
    if hot:
        page.draw_rect(pymupdf.Rect(x0, y0, x0 + 140, y0 + 48), radius=0.12, fill=ACCENT, color=None)
        nx = x0 + 12
    else:
        page.draw_rect(pymupdf.Rect(x0, y0, x0 + 140, y0 + 48), radius=0.12,
                       fill=WHITE, color=None, fill_opacity=0.12)
        page.draw_rect(pymupdf.Rect(x0 + 12, y0 + 12, x0 + 15, y0 + 15), fill=ACCENT, color=None)
        nx = x0 + 22
    fs = 17
    while MEAS["unisb"].text_length(num, fs) > (116 if hot else 108) and fs > 11:
        fs -= 1
    page.insert_text((nx, y0 + 27), num, fontname="unisb", fontsize=fs, color=WHITE)
    for k, ln in enumerate(label.split("\n")):
        page.insert_text((x0 + 12, y0 + 38 + k*9), ln, fontname="latom", fontsize=7.2, color=WHITE)

footer(page, dark=False, num=29)

# --------------------------- набор текста -----------------------------------
p1, p2 = doc[0], doc[1]
cols = [Col(p1, 45, 648, 776, WHITE), Col(p1, 216, 648, 776, WHITE),
        Col(p1, 387, 648, 776, WHITE),
        Col(p2, 45, 56, 776, BLACK),
        Col(p2, 216, 276, 776, BLACK),
        Col(p2, 387, 276, 776, BLACK)]
put_paras(cols, [P1, P2, P3, P4, P5, P6, P7])

# --------------------------- врезка и фото в третьей колонке полосы 2 -------
c3 = cols[5]
qy = c3.y + 18
p2.draw_rect(pymupdf.Rect(387, qy, 429, qy + 2.4), fill=ACCENT, color=None)
QUOTE = ("Без культуры сбора даже самые мощные заводы "
         "останутся без сырья")
qfont = MEAS["serifi"]
qlines, cur = [], ""
for wd in QUOTE.split(" "):
    t = (cur + " " + wd).strip()
    if qfont.text_length(t, 13.5) > 150 and cur:
        qlines.append(cur); cur = wd
    else:
        cur = t
qlines.append(cur)
qy += 26
for ln in qlines:
    p2.insert_text((387, qy), ln, fontname="serifi", fontsize=13.5, color=DARK)
    qy += 19

py = qy + 14
if 776 - py >= 120:
    p2.insert_image(pymupdf.Rect(387, py, 537, 776), filename="tires_side.jpg")

doc.set_metadata({"title": "Старые шины — ценный ресурс", "author": "Ирина Камаева", "subject": "Автомобильные дороги, № 12 | 2026", "creator": "Vibe Code"})
doc.subset_fonts()
doc.save("Старые_шины_верстка.pdf", garbage=4, deflate=True)
print("OK, страниц:", len(doc))
