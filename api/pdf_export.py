"""pdf_export.py — генерация PDF-гороскопа через ReportLab (v2: по Луне + развлечения).

Структура:
  - обложка с ночным баннером, именем, лентой знаков, summary
  - SVG натальная карта
  - 5 планет с персональными текстами
  - аспекты (цветовая кодировка)
  - прогноз 2027 ПО ЛУНЕ
  - развлекательный блок (счастливые атрибуты, совместимость, настроение дня, лакомство, цитата)
  - реальные транзиты по месяцам
  - дисклеймер

Дизайн: «ночная карта» — глубокий индиго + золотой акцент + серебряная Луна.
Шрифты: DejaVu Sans/Serif (кириллица + знаки зодиака).
"""
from __future__ import annotations
import io, os
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle,
    PageBreak, Flowable
)

_FONTS_REGISTERED = False
def _register_fonts():
    global _FONTS_REGISTERED
    if _FONTS_REGISTERED:
        return
    pdfmetrics.registerFont(TTFont("DJV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
    pdfmetrics.registerFont(TTFont("DJV-B", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
    pdfmetrics.registerFont(TTFont("DJV-I", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
    pdfmetrics.registerFont(TTFont("DJV-Serif", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"))
    pdfmetrics.registerFont(TTFont("DJV-Serif-B", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"))
    from reportlab.pdfbase.pdfmetrics import registerFontFamily
    registerFontFamily("DJV", normal="DJV", bold="DJV-B", italic="DJV-I", boldItalic="DJV-B")
    registerFontFamily("DJV-Serif", normal="DJV-Serif", bold="DJV-Serif-B", italic="DJV-Serif", boldItalic="DJV-Serif-B")
    _FONTS_REGISTERED = True


# палитра «ночная карта»: индиго + золото + серебро
C_BG_NIGHT = HexColor("#1a1738")
C_BG_NIGHT2 = HexColor("#2d2654")
C_GOLD = HexColor("#e8b84b")
C_GOLD_DARK = HexColor("#b8911f")
C_MOON = HexColor("#e8e6f0")
C_INK = HexColor("#2b2440")
C_INK_SOFT = HexColor("#5a5070")
C_MUTED = HexColor("#8a82a0")
C_PANEL = HexColor("#f6f3fa")
C_PANEL2 = HexColor("#ece6f5")
C_BORDER = HexColor("#cfc6e0")


class CoverBanner(Flowable):
    """Декоративный ночной баннер с луной и звёздами для обложки."""
    def __init__(self, width, height=70*mm):
        super().__init__()
        self.width = width
        self.height = height
    def wrap(self, *args):
        return self.width, self.height
    def draw(self):
        c = self.canv
        c.setFillColor(C_BG_NIGHT)
        c.rect(0, 0, self.width, self.height, fill=1, stroke=0)
        # луна (серебро с золотым контуром)
        mx, my, mr = self.width - 35*mm, self.height - 25*mm, 14*mm
        c.setFillColor(C_MOON)
        c.setStrokeColor(C_GOLD)
        c.setLineWidth(1.2)
        c.circle(mx, my, mr, fill=1, stroke=1)
        # кратеры
        c.setFillColor(C_BG_NIGHT2)
        c.setFillAlpha(0.4)
        c.circle(mx-3*mm, my+2*mm, 1.8*mm, fill=1, stroke=0)
        c.circle(mx+2*mm, my-3*mm, 1.2*mm, fill=1, stroke=0)
        c.circle(mx-1*mm, my-2*mm, 1*mm, fill=1, stroke=0)
        c.setFillAlpha(1)
        # звёзды
        c.setFillColor(C_GOLD)
        import random
        random.seed(7)
        for _ in range(18):
            sx = random.uniform(8, self.width - 50*mm)
            sy = random.uniform(8, self.height - 8)
            sr = random.choice([0.4, 0.6, 0.8, 0.5])
            c.circle(sx, sy, sr, fill=1, stroke=0)
        # золотая линия снизу
        c.setStrokeColor(C_GOLD)
        c.setLineWidth(1.5)
        c.line(0, 0, self.width, 0)


def _styles():
    s = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("title", parent=s["Title"], fontName="DJV-Serif-B",
                                fontSize=30, textColor=C_GOLD, alignment=TA_CENTER, spaceAfter=4, leading=34),
        "petname": ParagraphStyle("petname", parent=s["Normal"], fontName="DJV-Serif-B",
                                  fontSize=22, textColor=C_BG_NIGHT, alignment=TA_CENTER, spaceAfter=4, leading=26),
        "kicker": ParagraphStyle("kicker", parent=s["Normal"], fontName="DJV",
                                 fontSize=8, textColor=C_GOLD_DARK, alignment=TA_CENTER, spaceAfter=8, leading=11),
        "h1": ParagraphStyle("h1", parent=s["Heading1"], fontName="DJV-Serif-B",
                             fontSize=17, textColor=C_BG_NIGHT, spaceBefore=14, spaceAfter=8, leading=22),
        "h2": ParagraphStyle("h2", parent=s["Heading2"], fontName="DJV-Serif-B",
                             fontSize=13, textColor=C_GOLD_DARK, spaceBefore=10, spaceAfter=6, leading=16),
        "body": ParagraphStyle("body", parent=s["Normal"], fontName="DJV",
                               fontSize=10, textColor=C_INK, alignment=TA_JUSTIFY, leading=15, spaceAfter=6),
        "small": ParagraphStyle("small", parent=s["Normal"], fontName="DJV",
                                fontSize=8.5, textColor=C_MUTED, leading=12, spaceAfter=3),
        "summary": ParagraphStyle("summary", parent=s["Normal"], fontName="DJV",
                                  fontSize=10, textColor=C_INK, alignment=TA_LEFT, leading=15, spaceAfter=6),
        "label": ParagraphStyle("label", parent=s["Normal"], fontName="DJV-B",
                                fontSize=10.5, textColor=C_BG_NIGHT, spaceAfter=2, leading=14),
        "accent": ParagraphStyle("accent", parent=s["Normal"], fontName="DJV",
                                 fontSize=9.5, textColor=C_INK, leading=14, spaceAfter=4),
        "fun_label": ParagraphStyle("fun_label", parent=s["Normal"], fontName="DJV-B",
                                    fontSize=9, textColor=C_GOLD_DARK, spaceAfter=1, leading=12),
        "fun_val": ParagraphStyle("fun_val", parent=s["Normal"], fontName="DJV",
                                  fontSize=9.5, textColor=C_INK, spaceAfter=6, leading=13),
        "quote": ParagraphStyle("quote", parent=s["Normal"], fontName="DJV-Serif",
                                fontSize=11, textColor=C_BG_NIGHT2, alignment=TA_CENTER,
                                spaceBefore=8, spaceAfter=8, leading=16, leftIndent=15, rightIndent=15),
        "disclaimer": ParagraphStyle("disclaimer", parent=s["Normal"], fontName="DJV",
                                     fontSize=8, textColor=C_MUTED, alignment=TA_CENTER, leading=11),
    }


def _svg_to_image(svg_string: str, width_mm: float = 150):
    if not svg_string:
        return None
    try:
        import cairosvg
        # Старый SVG мог использовать CSS-переменные; новый SVG — hex-цвета
        # и рендерит как чёрный. Резолвим их в реальные hex-значения заранее.
        from calculator import resolve_css_vars
        svg_resolved = resolve_css_vars(svg_string)
        png_buf = cairosvg.svg2png(bytestring=svg_resolved.encode("utf-8"),
                                   output_width=900, output_height=900,
                                   background_color="#ffffff")
        return Image(io.BytesIO(png_buf), width=width_mm * mm, height=width_mm * mm)
    except Exception:
        return None


def generate_pdf(horoscope_data: dict) -> bytes:
    _register_fonts()
    styles = _styles()

    buf = io.BytesIO()
    page_w, page_h = A4
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=16*mm, rightMargin=16*mm,
        topMargin=16*mm, bottomMargin=16*mm,
        title=f"Гороскоп — {horoscope_data.get('pet_name','питомец')}",
        author="Лапки",
    )
    content_w = page_w - 32*mm

    story = []
    pet_name = horoscope_data.get("pet_name", "питомец")
    interp = horoscope_data.get("interpretation", {})
    chart = horoscope_data.get("chart", {})
    transit = horoscope_data.get("transit_forecast")
    fun = interp.get("fun", {})

    # ─── обложка ───
    story.append(CoverBanner(content_w, 70*mm))
    story.append(Spacer(1, 8*mm))
    story.append(Paragraph("ГОРОСКОП · ПЕРСОНАЛЬНЫЙ · ДЛЯ ПИТОМЦА", styles["kicker"]))
    story.append(Paragraph("Хвостатый лунный гороскоп", styles["title"]))
    story.append(Paragraph(pet_name, styles["petname"]))
    species_ru = {"dog": "собака", "cat": "кошка", "other": "питомец"}.get(
        horoscope_data.get("species", ""), "питомец")
    birth_info = f"{species_ru.capitalize()} · {horoscope_data.get('birth_date','')} · 12:00 мск"
    story.append(Paragraph(birth_info, styles["small"]))
    story.append(Paragraph(horoscope_data.get("birth_place", ""), styles["small"]))
    story.append(Spacer(1, 5*mm))

    if interp.get("chart_summary"):
        story.append(Paragraph(interp["chart_summary"], ParagraphStyle(
            "strip", parent=styles["small"], fontSize=13, textColor=C_GOLD_DARK,
            alignment=TA_CENTER, spaceAfter=8)))
    moon = interp.get("emotions")
    if moon:
        story.append(Paragraph(
            f"☽ Лунный знак: <b>{moon['sign_glyph']} {moon['sign']}</b> — по нему строится прогноз года",
            ParagraphStyle("moon", parent=styles["small"], fontSize=9.5,
                           textColor=C_BG_NIGHT2, alignment=TA_CENTER, spaceAfter=8)))
    story.append(Spacer(1, 3*mm))

    if interp.get("summary"):
        story.append(Paragraph(interp["summary"], styles["summary"]))

    story.append(PageBreak())

    # ─── натальная карта ───
    svg = horoscope_data.get("chart_svg")
    if svg:
        img = _svg_to_image(svg, width_mm=150)
        if img:
            story.append(Paragraph("Натальная карта", styles["h1"]))
            story.append(img)
            story.append(Spacer(1, 6*mm))
            story.append(PageBreak())

    # ─── 5 планет ───
    story.append(Paragraph("Характер и темперамент", styles["h1"]))
    order = ["personality", "emotions", "communication", "love_language", "energy"]
    for key in order:
        b = interp.get(key)
        if not b:
            continue
        degree_str = f" ({b['degree']:.2f}°)" if b.get("degree") is not None else ""
        story.append(Paragraph(
            f"{b['sign_glyph']} {b['label']} — {b['sign']}{degree_str}", styles["label"]))
        story.append(Paragraph(b["text"], styles["body"]))
        story.append(Spacer(1, 2*mm))

    # ─── аспекты ───
    aspect_notes = interp.get("aspect_notes", [])
    if aspect_notes:
        story.append(Spacer(1, 4*mm))
        story.append(Paragraph("Связи между планетами (аспекты)", styles["h1"]))
        planet_ru = {"sun": "Солнце", "moon": "Луна", "mercury": "Меркурий",
                     "venus": "Венера", "mars": "Марс"}
        for an in aspect_notes:
            color = "#b03a2e" if an["quality"] == "tense" else ("#2e7d5b" if an["quality"] == "flowing" else "#b8911f")
            pa = planet_ru.get(an["planet_a"], an["planet_a"])
            pb = planet_ru.get(an["planet_b"], an["planet_b"])
            head = (f"<font color='{color}'>{an['aspect_glyph']} {an['aspect_type']}</font>: "
                    f"{pa} — {pb} "
                    f"<font size='8' color='#8a82a0'>({an['quality_name']}, орб {an['orb']}°)</font>")
            story.append(Paragraph(head, styles["label"]))
            story.append(Paragraph(an["note"], styles["accent"]))
            story.append(Spacer(1, 2*mm))

    # ─── прогноз 2027 ПО ЛУНЕ ───
    fc = interp.get("forecast_2027")
    if fc:
        story.append(PageBreak())
        story.append(Paragraph(f"Прогноз на {fc['year']} год (по Луне)", styles["h1"]))
        story.append(Paragraph(
            f"☽ {fc['sign_glyph']} {fc['sign']} — {pet_name} в {fc['year']} году",
            styles["h2"]))
        story.append(Paragraph(fc["text"], styles["body"]))

    # ─── развлекательный блок ───
    if fun:
        story.append(Spacer(1, 6*mm))
        story.append(Paragraph("Развлекательная астрология", styles["h1"]))
        story.append(Paragraph(f"Жизненная мудрость {pet_name}", styles["h2"]))
        story.append(Paragraph(f"«{fun.get('quote','')}»", styles["quote"]))

        mood = fun.get("mood_today", {})
        mood_str = f"{mood.get('score','—')}/10 — {mood.get('word','')}"
        rows = [
            [Paragraph("Счастливый цвет", styles["fun_label"]),
             Paragraph(f"<font color='{fun.get('lucky_color_hex','#888')}'>●</font>  {fun.get('lucky_color','—')}", styles["fun_val"])],
            [Paragraph("Счастливый день", styles["fun_label"]),
             Paragraph(str(fun.get("lucky_day","—")), styles["fun_val"])],
            [Paragraph("Счастливое число", styles["fun_label"]),
             Paragraph(str(fun.get("lucky_number","—")), styles["fun_val"])],
            [Paragraph("Настроение сегодня", styles["fun_label"]),
             Paragraph(mood_str, styles["fun_val"])],
        ]
        t = Table(rows, colWidths=[50*mm, content_w-50*mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,-1), C_PANEL),
            ("BOX", (0,0), (-1,-1), 0.6, C_BORDER),
            ("INNERGRID", (0,0), (-1,-1), 0.4, C_BORDER),
            ("VALIGN", (0,0), (-1,-1), "TOP"),
            ("LEFTPADDING", (0,0), (-1,-1), 8),
            ("RIGHTPADDING", (0,0), (-1,-1), 8),
            ("TOPPADDING", (0,0), (-1,-1), 6),
            ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ]))
        story.append(t)
        story.append(Spacer(1, 4*mm))

        story.append(Paragraph("Любимое лакомство", styles["fun_label"]))
        story.append(Paragraph(fun.get("treat","—"), styles["fun_val"]))
        story.append(Paragraph("Идеальное занятие", styles["fun_label"]))
        story.append(Paragraph(fun.get("activity","—"), styles["fun_val"]))

        story.append(Spacer(1, 4*mm))
        comp = " + ".join(fun.get("compatible_signs", [])) or "—"
        incomp = " + ".join(fun.get("incompatible_signs", [])) or "—"
        story.append(Paragraph("Совместимость (по луне)", styles["h2"]))
        story.append(Paragraph(f"<b>Друзья:</b> {comp}", styles["accent"]))
        story.append(Paragraph(f"<b>«Сложные»:</b> {incomp}", styles["accent"]))

    # ─── транзиты по месяцам ───
    if transit:
        story.append(PageBreak())
        story.append(Paragraph("Реальные транзиты 2027 (по месяцам)", styles["h1"]))
        story.append(Paragraph(transit.get("note", ""), styles["small"]))
        story.append(Spacer(1, 3*mm))

        story.append(Paragraph("Ключевые темы года", styles["h2"]))
        for yt in transit.get("year_themes", []):
            story.append(Paragraph(
                f"{yt['glyph']} <b>{yt['planet']}</b>: {yt['movement']}", styles["label"]))
            story.append(Paragraph(yt["theme"], styles["accent"]))
            story.append(Spacer(1, 2*mm))

        story.append(Spacer(1, 3*mm))
        story.append(Paragraph("Прогноз по месяцам", styles["h2"]))
        for m in transit.get("months", []):
            story.append(Paragraph(f"<b>{m['month_name']}</b>", styles["label"]))
            story.append(Paragraph(m["text"], styles["accent"]))

    story.append(Spacer(1, 8*mm))
    story.append(Paragraph(
        "Развлекательный гороскоп. Не является ветеринарной рекомендацией. "
        "Расчёт: Astronomy Engine (MIT), 12:00 мск, Москва.",
        styles["disclaimer"]))

    doc.build(story)
    pdf_bytes = buf.getvalue()
    buf.close()
    return pdf_bytes


if __name__ == "__main__":
    import sys, json
    sys.path.insert(0, os.path.dirname(__file__))
    from calculator import calculate_natal_chart
    from interpreter import build_interpretation
    from transits import calculate_transits_2027, build_transit_forecast
    from calculator import generate_chart_svg

    chart = calculate_natal_chart(2025, 2, 22, 55.75, 37.61, "Europe/Moscow")
    interp = build_interpretation(chart, "Тест", "dog", "2025-02-22")
    svg = generate_chart_svg("Тест", 2025, 2, 22, 55.75, 37.61, "Europe/Moscow")
    t = build_transit_forecast(calculate_transits_2027(chart, 55.75, 37.61, "Europe/Moscow"))
    data = {
        "pet_name":"Тест","species":"dog","birth_date":"2025-02-22",
        "birth_time":"12:00","birth_place":"Москва, Россия",
        "chart":chart,"chart_svg":svg,
        "interpretation":interp,"transit_forecast":t,
    }
    pdf = generate_pdf(data)
    out = "/tmp/test_horoscope_v2.pdf"
    with open(out, "wb") as f: f.write(pdf)
    print(f"PDF: {len(pdf)} байт -> {out}")
