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
LEAD = ("Один из самых ярких трендов последних лет — технологии «зеленого» строительства, "
        "которые перестали быть экзотикой и превратились в рабочий инструмент проектировщиков.")

P1 = para("Яркий пример такого подхода — модульная система. Это не просто укрепление откосов, а настоящее "
          "инженерное произведение, которое со временем покрывается травой и кустарником, становясь частью "
          "природного пейзажа. Система представляет собой сборные модули из сетки двойного кручения "
          "(ячейка 8×10), усиленные панелями из сварной металлической сетки в лицевой грани. Специальные "
          "треугольные распорки задают нужный угол наклона — 45°, 60°, 65° или 70°, — а геомат и биополотно "
          "ускоряют формирование естественного растительного покрова. Плодородный грунт укладывается с "
          "обратной стороны лицевой грани слоем 30–50 см, создавая идеальные условия для роста растений. "
          "Такая конструкция особенно востребована в южных регионах России, где растительность приживается "
          "быстро и охотно.",
          accents=("8×10", "45°, 60°, 65° или 70°", "30–50 см"))
P2 = para("Технология монтажа продумана до мелочей — и именно в этой простоте кроется ее главное "
          "преимущество. Модули поступают на объект в собранном виде, что сводит к минимуму риск ошибок "
          "при установке. Сначала элементы разворачивают на подготовленной и выровненной поверхности, "
          "расправляя все складки. Затем поднимают лицевую панель, раскрывают треугольные распорки и "
          "фиксируют их — так задается проектный угол наклона. Соседние модули соединяются С-образными "
          "скобами с шагом не более 200 мм, образуя непрерывную армирующую плоскость.",
          accents=("200 мм",))
P3 = para("За лицевой гранью укладывается слой плодородного грунта толщиной около 50 см — именно он "
          "становится питательной средой для будущей растительности. Затем производится послойная отсыпка "
          "и уплотнение грунта обратной засыпки. Высота каждого слоя не должна превышать 0,5 м. Здесь "
          "важно соблюдать осторожность — в зоне до 1 метра от лицевой грани нельзя использовать тяжелую "
          "технику с вибрацией, уплотнение ведется ручными вибраторами или катками без вибрации, чтобы не "
          "повредить конструкцию. Завершающий штрих — укладка биополотна и нанесение растительного грунта "
          "с семенами районированных трав. При высоте конструкций свыше 7–8 м в почву добавляют торфяную "
          "крошку — она удерживает влагу и ускоряет прорастание. Уже через несколько месяцев склон "
          "начинает зеленеть, а через год-два полностью сливается с окружающим ландшафтом.",
          accents=("0,5 м", "7–8 м"))
P4 = para("Один из самых заметных объектов — совмещенная дорога Адлер — Альпика-Сервис в Сочи. "
          "Армогрунтовая конструкция здесь имеет длину 1050 м и высоту 15 м. Проект изначально создавался "
          "под железную дорогу для поезда «Ласточка», и уже прошел серьезную проверку. После интенсивных "
          "осадков стенку обследовали проектировщики, но повреждений не обнаружили — обошлось только "
          "разбором завалов. Это хороший пример того, как «зеленая» технология работает не только на "
          "эстетику, но и на надежность в сложных условиях Черноморского побережья.",
          accents=("1050 м", "15 м"))
P5 = para("В районе Геленджика на автомобильной дороге Прасковеева — Молоканова Щель трасса проходит "
          "через глубокий овраг. Устройство обычной насыпи потребовало бы колоссального объема грунта, "
          "поэтому специалисты проектной организации, выполняющие заказ, вместе с инженерами-изготовителями "
          "запроектировали армогрунтовую подпорную стенку максимальной высотой 21,7 м. Для России на тот "
          "момент это была первая конструкция такой высоты — и важный прецедент для дорожного строительства "
          "на юге.",
          accents=("21,7 м",))
P6 = para("Отдельного упоминания заслуживают входные порталы Горского тоннеля, где высота армированной "
          "насыпи составляет 18 м, а суммарная высота с учетом вышележащего откоса достигает 32 м. Это уже "
          "не просто укрепление склона, а элемент инфраструктуры тоннеля, который визуально «растворяется» "
          "в ландшафте. Одним словом, это идеальный пример, где технология работает на стыке искусственного "
          "сооружения и природной среды.",
          accents=("18 м", "32 м"))
P7 = para("Также интересен пример в центральной полосе России. Ближе к столице, в городском округе "
          "Котельники, в ноябре 2019 года была смонтирована система высотой 24 м и длиной 340 погонных "
          "метров. Это показывает, что технология востребована не только в горах и на юге, но и в проектах "
          "по созданию, благоустройству и развитию комфортной городской среды, где нужно укрепить рельеф и "
          "одновременно сохранить визуальную привлекательность.",
          accents=("24 м", "340 погонных метров"))
P8 = para("На Сахалине технологию применили для защиты склона, сложенного текучими грунтами, над "
          "трубопроводом «Сахалин-2». Угроза обрушения насыпи была реальной, и решение сделали в виде "
          "нескольких террас. Расчет выполняли в программе с 3D-графикой, а проект одобрил не только "
          "заказчик, но и экологические организации. Работы заняли всего около трех месяцев — с сентября "
          "по ноябрь 2008 года. Этот пример хорошо показывает, что «зеленая» система умеет решать и сугубо "
          "инженерные, противоаварийные задачи.",
          accents=("трех месяцев",))
P9 = para("Для полноты картины стоит упомянуть и Вятские Поляны. Там возведена самая высокая в России "
          "стенка — 30 м, причем объект связан с добывающей отраслью. Это показывает диапазон применений "
          "армогрунтовых систем в России — от транспортных объектов до промышленных площадок.",
          accents=("30 м",))

CONSTR_CARDS = [("8×10", "ячейка сетки двойного\nкручения, мм"),
                ("45–70°", "углы наклона,\nзадаваемые распорками"),
                ("30–50 см", "слой плодородного грунта\nза лицевой гранью"),
                ("200 мм", "максимальный шаг\nС-образных скоб"),
                ("0,5 м", "максимальная высота\nслоя отсыпки"),
                ("7–8 м", "при такой высоте\nдобавляют торфяную крошку")]

OBJ_CARDS = [("15 м", "Сочи, совмещенная дорога\nАдлер — Альпика-Сервис"),
             ("21,7 м", "Геленджик, дорога Прасковеева —\nМолоканова Щель"),
             ("32 м", "Горский тоннель, высота\nс учетом откоса"),
             ("24 м", "Котельники, 340 пог. м,\nноябрь 2019 года"),
             ("3 мес.", "Сахалин, защита склона\nнад «Сахалином-2», 2008"),
             ("30 м", "Вятские Поляны,\nрекорд России")]

doc = pymupdf.open()

def newpage():
    p = doc.new_page(width=W, height=H)
    for k, v in FONTS.items():
        p.insert_font(fontname=k, fontfile=v)
    return p

def stat_chip(page, rect, num, num_fs, l1, l2, fill, opacity=1.0, label_color=WHITE):
    page.draw_rect(pymupdf.Rect(*rect), radius=0.14, fill=fill, color=None, fill_opacity=opacity)
    x = rect[0] + 18
    fs = num_fs
    while MEAS["unib"].text_length(num, fs) > (rect[2] - rect[0] - 36) and fs > 12:
        fs -= 1
    page.insert_text((x, rect[1] + 56), num, fontname="unib", fontsize=fs, color=WHITE)
    page.insert_text((x, rect[1] + 71), l1, fontname="latom", fontsize=8.5, color=label_color)
    page.insert_text((x, rect[1] + 81), l2, fontname="latom", fontsize=8.5, color=label_color)

# ============================ ПОЛОСА 1 (титульная, тёмная) ==================
page = newpage()
page.draw_rect(pymupdf.Rect(0, 0, W, H), fill=DARK, color=None)
rubric(page, dark=True)
page.insert_image(pymupdf.Rect(45, 57, 550, 390), filename="green_hero.jpg")
page.draw_rect(pymupdf.Rect(0, 57, W, 107), fill=DARK, color=None, fill_opacity=0.55)
page.draw_rect(pymupdf.Rect(0, 322, W, 391), fill=DARK, color=None, fill_opacity=0.75)

stat_chip(page, (408, 234, 550, 326), "30 м", 40,
          "самая высокая армогрунтовая", "стенка в России", ACCENT)
stat_chip(page, (256, 234, 392, 326), "21,7 м", 32,
          "первая конструкция", "такой высоты, Геленджик", DARK, opacity=0.82, label_color=ACCENT)

page.insert_text((45, 381), "«ЗЕЛЕНЫЙ СВЕТ»", fontname="unib", fontsize=40, color=WHITE)
page.insert_text((45, 427), "ДЛЯ ДОРОЖНЫХ ПРОЕКТОВ", fontname="unib", fontsize=28, color=ACCENT)

cx = 45
for label, name in (("Текст: ", "Ирина Камаева"), ("     Фото: ", "iStockphoto")):
    page.insert_text((cx, 468), label, fontname="latobi", fontsize=9, color=WHITE)
    cx += MEAS["latobi"].text_length(label, 9)
    page.insert_text((cx, 468), name, fontname="lato", fontsize=9, color=WHITE)
    cx += MEAS["lato"].text_length(name, 9)

ly = 496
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

footer(page, dark=True, num=30)

# ============================ ПОЛОСА 2 (светлая) ============================
page = newpage()
page.draw_rect(pymupdf.Rect(0, 0, W, H), fill=LIGHT, color=None)
rubric(page, dark=False)

page.draw_rect(pymupdf.Rect(222, 56, 550, 262), fill=DARK, color=None)
page.insert_text((238, 78), spaced("КОНСТРУКЦИЯ"), fontname="unim", fontsize=8, color=ACCENT)
for i, (num, label) in enumerate(CONSTR_CARDS):
    r, c = divmod(i, 2)
    x0 = 238 + c * 148
    y0 = 92 + r * 56
    hot = i in (1, 3)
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

# тёмная лента «объекты и рекорды» внизу
page.draw_rect(pymupdf.Rect(45, 580, 550, 776), fill=DARK, color=None)
page.insert_text((61, 606), spaced("ОБЪЕКТЫ И РЕКОРДЫ"), fontname="unim", fontsize=8, color=ACCENT)
for i, (num, label) in enumerate(OBJ_CARDS):
    r, c = divmod(i, 3)
    x0 = 61 + c * 166
    y0 = 620 + r * 72
    page.draw_rect(pymupdf.Rect(x0, y0, x0 + 150, y0 + 62), radius=0.10,
                   fill=WHITE, color=None, fill_opacity=0.10)
    fs = 20
    while MEAS["unib"].text_length(num, fs) > 122 and fs > 12:
        fs -= 1
    page.insert_text((x0 + 12, y0 + 28), num, fontname="unib", fontsize=fs, color=ACCENT)
    for k, ln in enumerate(label.split("\n")):
        page.insert_text((x0 + 12, y0 + 42 + k*9), ln, fontname="latom", fontsize=7.2, color=WHITE)

footer(page, dark=False, num=31)

# ============================ ПОЛОСА 3 (светлая) ============================
page = newpage()
page.draw_rect(pymupdf.Rect(0, 0, W, H), fill=LIGHT, color=None)
rubric(page, dark=False)
page.insert_image(pymupdf.Rect(45, 56, 550, 300), filename="green_band.jpg")

footer(page, dark=False, num=32)

# --------------------------- набор текста -----------------------------------
p1, p2, p3 = doc[0], doc[1], doc[2]
cols = [Col(p1, 45, 648, 776, WHITE), Col(p1, 216, 648, 776, WHITE), Col(p1, 387, 648, 776, WHITE),
        Col(p2, 45, 56, 556, BLACK),
        Col(p2, 216, 276, 556, BLACK),
        Col(p2, 387, 276, 556, BLACK),
        Col(p3, 45, 330, 776, BLACK),
        Col(p3, 216, 330, 776, BLACK),
        Col(p3, 387, 330, 776, BLACK)]
put_paras(cols, [P1, P2, P3, P4, P5, P6, P7, P8, P9])

# врезка в последней колонке полосы 3
c3 = cols[8]
qy = c3.y + 18
p3.draw_rect(pymupdf.Rect(387, qy, 429, qy + 2.4), fill=ACCENT, color=None)
QUOTE = ("Через год-два стенка полностью сливается с окружающим ландшафтом")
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
    p3.insert_text((387, qy), ln, fontname="serifi", fontsize=13.5, color=DARK)
    qy += 19

py = qy + 14
ph = min(300.0, 776 - py)
if ph >= 170:
    p3.insert_image(pymupdf.Rect(387, py, 537, py + ph), filename="green_side.jpg")

doc.set_metadata({"title": "«Зеленый свет» для дорожных проектов", "author": "Ирина Камаева",
                  "subject": "Автомобильные дороги, № 12 | 2026", "creator": "Vibe Code"})
doc.subset_fonts()
doc.save("Зеленый_свет_верстка.pdf", garbage=4, deflate=True)
print("OK, страниц:", len(doc))
