#!/usr/bin/env python3
"""Создание редактируемого Word-документа из письма Минсельхоза России."""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor, Twips

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "Выгрузки"
DATA_DIR = ROOT / "Данные"
EMBLEM = DATA_DIR / "герб.png"
OUT_DOCX = OUT_DIR / "Письмо_Минсельхоз_Депагроразвитие_10-28.docx"
OUT_TXT = OUT_DIR / "Письмо_Минсельхоз_Депагроразвитие_10-28.txt"

FONT = "Times New Roman"


def set_run_font(run, size_pt, bold=False, italic=False):
    run.font.name = FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor(0, 0, 0)


def set_paragraph_format(
    paragraph,
    *,
    align=WD_ALIGN_PARAGRAPH.LEFT,
    space_before=0,
    space_after=0,
    line_spacing=1.15,
    first_line_indent=None,
    left_indent=None,
    right_indent=None,
):
    pf = paragraph.paragraph_format
    pf.alignment = align
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    if first_line_indent is not None:
        pf.first_line_indent = first_line_indent
    if left_indent is not None:
        pf.left_indent = left_indent
    if right_indent is not None:
        pf.right_indent = right_indent


def add_centered_line(cell_or_doc, text, size, bold=False, space_after=0, space_before=0):
    if hasattr(cell_or_doc, "paragraphs") and cell_or_doc.paragraphs and cell_or_doc.paragraphs[0].text == "":
        p = cell_or_doc.paragraphs[0]
    else:
        p = cell_or_doc.add_paragraph()
    set_paragraph_format(
        p,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=space_before,
        space_after=space_after,
        line_spacing=1.0,
    )
    run = p.add_run(text)
    set_run_font(run, size, bold=bold)
    return p


def clear_cell(cell):
    for p in cell.paragraphs:
        p.clear()


def set_cell_borders(cell, **sides):
    """sides: top/left/bottom/right = (sz, color_hex) or None to remove."""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        element = OxmlElement(f"w:{edge}")
        spec = sides.get(edge)
        if spec is None:
            element.set(qn("w:val"), "nil")
        else:
            sz, color = spec
            element.set(qn("w:val"), "single")
            element.set(qn("w:sz"), str(sz))
            element.set(qn("w:space"), "0")
            element.set(qn("w:color"), color)
        tcBorders.append(element)
    tcPr.append(tcBorders)


def add_body_paragraph(doc, text):
    p = doc.add_paragraph()
    set_paragraph_format(
        p,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        space_before=0,
        space_after=0,
        line_spacing=1.15,
        first_line_indent=Cm(1.25),
    )
    run = p.add_run(text)
    set_run_font(run, 12)
    return p


def build_document():
    doc = Document()

    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(1.5)
    section.top_margin = Cm(1.2)
    section.bottom_margin = Cm(1.5)

    # --- Шапка: бланк слева + адресат справа ---
    table = doc.add_table(rows=1, cols=2)
    table.autofit = False
    table.columns[0].width = Cm(9.0)
    table.columns[1].width = Cm(8.0)
    left, right = table.rows[0].cells
    left.width = Cm(9.0)
    right.width = Cm(8.0)
    for cell in (left, right):
        set_cell_borders(cell, top=None, left=None, bottom=None, right=None)
        clear_cell(cell)

    # Герб
    p_img = left.paragraphs[0]
    set_paragraph_format(p_img, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.0)
    if EMBLEM.exists():
        run = p_img.add_run()
        run.add_picture(str(EMBLEM), width=Cm(1.6))

    add_centered_line(left, "МИНИСТЕРСТВО", 11, bold=True)
    add_centered_line(left, "СЕЛЬСКОГО ХОЗЯЙСТВА", 11, bold=True)
    add_centered_line(left, "РОССИЙСКОЙ ФЕДЕРАЦИИ", 11, bold=True)
    add_centered_line(left, "(Минсельхоз России)", 11, bold=True, space_after=4)
    add_centered_line(left, "ДЕПАРТАМЕНТ РАЗВИТИЯ", 11, bold=True)
    add_centered_line(left, "СЕЛЬСКИХ ТЕРРИТОРИЙ", 11, bold=True)
    add_centered_line(left, "(Депагроразвитие)", 11, space_after=4)
    add_centered_line(left, "Орликов пер., 1/11, Москва, 107139", 9)
    add_centered_line(left, "Для телеграмм: Москва 84 Минроссельхоз", 9)
    add_centered_line(left, "тел: (495) 607-81-07; факс: (499) 975-31-28,", 9)
    add_centered_line(left, "E-mail: pr.depagrorazv@mcx.ru", 9, space_after=6)

    # Адресат
    addr_lines = [
        "Главе КФХ Фатихова И.К.",
        "Фатихову И.К.",
        "422019 Республика Татарстан,",
        "Арский район, д. Нижний",
        "Пшалым, ул. Комсомольская,",
        "д. 18",
    ]
    for i, line in enumerate(addr_lines):
        if i == 0 and right.paragraphs[0].text == "":
            p = right.paragraphs[0]
        else:
            p = right.add_paragraph()
        set_paragraph_format(
            p,
            align=WD_ALIGN_PARAGRAPH.LEFT,
            space_before=0,
            space_after=0,
            line_spacing=1.15,
            left_indent=Cm(0.3),
        )
        run = p.add_run(line)
        set_run_font(run, 12)

    # Исходящие реквизиты
    p = doc.add_paragraph()
    set_paragraph_format(p, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=6, space_after=0, line_spacing=1.0)
    # Табуляция: дата .... № номер
    tab_stops = p.paragraph_format.tab_stops
    tab_stops.add_tab_stop(Cm(4.5), WD_TAB_ALIGNMENT.LEFT)
    run = p.add_run("16.01.2025")
    set_run_font(run, 12)
    run = p.add_run("\t№ 10/28")
    set_run_font(run, 12)

    p = doc.add_paragraph()
    set_paragraph_format(p, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=0, space_after=8, line_spacing=1.0)
    run = p.add_run("На № ___________ от ___________")
    set_run_font(run, 12)

    # Обращение
    p = doc.add_paragraph()
    set_paragraph_format(
        p,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=6,
        space_after=8,
        line_spacing=1.15,
    )
    run = p.add_run("Уважаемый Ильяз Камилевич!")
    set_run_font(run, 12)

    body = [
        (
            "Депагроразвитие Минсельхоза России рассмотрел Ваше обращение, поступившее "
            "в адрес Минсельхоза России письмом от 16 декабря 2024 г. № 121, по вопросу "
            "строительства подъездных путей к животноводческим фермам в рамках федерального "
            "проекта «Развитие транспортной инфраструктуры на сельских территориях» "
            "государственной программы Российской Федерации «Комплексное развитие сельских "
            "территорий», утвержденной постановлением Правительства Российской Федерации "
            "от 31 мая 2019 г. № 696 (далее соответственно — Строительство подъездных путей, "
            "ФП Дороги, Госпрограмма), и сообщает следующее."
        ),
        (
            "В рамках ФП Дороги Минсельхозом России осуществляется оказание государственной "
            "поддержки субъектам Российской Федерации в форме субсидий из федерального бюджета "
            "на софинансирование расходных обязательств муниципальных образований, направленных "
            "на реализацию мероприятий по развитию транспортной инфраструктуры на сельских "
            "территориях (далее — мероприятия), в том числе по строительству, реконструкции, "
            "капитальному ремонту и ремонту автомобильных дорог общего пользования, ведущих "
            "от сети автомобильных дорог общего пользования к объектам социальной инфраструктуры "
            "и объектам агропромышленного комплекса (далее — объекты АПК), расположенным "
            "(планируемым к созданию) на сельских территориях."
        ),
        (
            "Порядок предоставления субсидии на реализацию мероприятий определяется в соответствии "
            "с критериями, определенными пунктом 11 Правил предоставления и распределения субсидий "
            "из федерального бюджета бюджетам субъектов Российской Федерации на развитие транспортной "
            "инфраструктуры на сельских территориях, приведенных в приложении № 9 к Госпрограмме "
            "(далее — Правила) с учетом приоритетности, установленной пунктом 4 Правил, на основании "
            "результатов их ранжирования в группах по федеральным округам в порядке, определенном "
            "пунктами 28, 30–32 Правил, в пределах лимитов бюджетных обязательств, доведенных "
            "Федеральному дорожному агентству на очередной финансовый год и плановый период."
        ),
        (
            "При этом мероприятия ранжируются в зависимости от заявленного приоритета и вида "
            "предполагаемых работ: в первую очередь — строительство и реконструкция, во вторую "
            "очередь — капитальный ремонт, в третью очередь — ремонт. Таким образом, мероприятия "
            "по строительству новых дорог в целях обеспечения транспортной доступности объектов, "
            "подъезд автомобильного транспорта к которым отсутствует, являются более приоритетными "
            "по сравнению с мероприятиями по их капитальному ремонту и ремонту."
        ),
        (
            "Важно отметить, что пунктом 10 Правил установлено, что не менее 10% объема финансового "
            "обеспечения реализации мероприятий должно быть обеспечено за счет средств внебюджетных "
            "источников с учетом затрат, понесенных на разработку проектно-сметной документации и "
            "прохождение государственной экспертизы в отношении каждой автомобильной дороги, "
            "предлагаемой к строительству (реконструкции) в рамках реализации ФП Дороги."
        ),
        (
            "Одновременно сообщаем, что за весь период реализации Госпрограммы в рамках заявочных "
            "кампаний на 2020–2024 годы и плановый период 2025–2026 годов в целях участия "
            "в распределении субсидий из федерального бюджета бюджетам субъектов Российской Федерации "
            "по объектам транспортной инфраструктуры на сельских территориях заявочная документация "
            "по Строительству подъездных путей Республикой Татарстан не направлялась."
        ),
        (
            "Для участия в следующих заявочных кампаниях в рамках ФП Дороги Госпрограммы заявочная "
            "документация по Строительству подъездных путей, включая копии проектной документации, "
            "копии заключения государственной экспертизы проектной документации и результатов "
            "инженерных изысканий, а также иные документы, подтверждающие стоимостные и объемные "
            "характеристики автомобильной дороги, перечисленные в пункте 9 Правил, а также письмо "
            "уполномоченного органа местного самоуправления, подтверждающее планируемое "
            "софинансирование указанного мероприятия за счет средств из внебюджетных источников, "
            "с приложением копий гарантийных писем хозяйствующих субъектов и иных лиц, может быть "
            "направлена Министерством сельского хозяйства и продовольствия Республики Татарстан "
            "в Минсельхоз России в период проведения заявочной кампании, определенной Минсельхозом "
            "России в соответствии с пунктом 12 Правил. Возможность финансирования автомобильной "
            "дороги определяется по итогам ранжирования автомобильных дорог, заявочная документация "
            "по которым направлена субъектами Российской Федерации, в группах по федеральным округам "
            "по количеству набранных ими баллов."
        ),
        (
            "На территории субъектов Российской Федерации, в свою очередь, для участия в ФП Дороги "
            "Госпрограммы действуют региональные порядки предоставления субсидий муниципальным "
            "образованиям, предусматривающие в том числе порядок формирования заявочной документации "
            "для участия в заявочной кампании."
        ),
        (
            "В связи с изложенным рекомендуем совместно с администрацией Арского муниципального "
            "района и Министерством сельского хозяйства и продовольствия Республики Татарстан "
            "подготовить заявочную документацию по Строительству подъездных путей с целью ее "
            "направления в Минсельхоз России для участия в заявочной кампании в рамках ФП Дороги "
            "Госпрограммы."
        ),
    ]

    for paragraph in body:
        add_body_paragraph(doc, paragraph)

    # Подпись
    sig = doc.add_table(rows=1, cols=2)
    sig.autofit = False
    sig.columns[0].width = Cm(9.0)
    sig.columns[1].width = Cm(8.0)
    left_sig, right_sig = sig.rows[0].cells
    for cell in (left_sig, right_sig):
        set_cell_borders(cell, top=None, left=None, bottom=None, right=None)
        clear_cell(cell)

    p = left_sig.paragraphs[0]
    set_paragraph_format(p, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=24, line_spacing=1.15)
    run = p.add_run("Заместитель директора")
    set_run_font(run, 12)

    p = right_sig.paragraphs[0]
    set_paragraph_format(p, align=WD_ALIGN_PARAGRAPH.RIGHT, space_before=24, line_spacing=1.15)
    run = p.add_run("Д.Л. Рябухина")
    set_run_font(run, 12)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc.save(OUT_DOCX)
    return body


def build_txt(body):
    lines = [
        "МИНИСТЕРСТВО",
        "СЕЛЬСКОГО ХОЗЯЙСТВА",
        "РОССИЙСКОЙ ФЕДЕРАЦИИ",
        "(Минсельхоз России)",
        "",
        "ДЕПАРТАМЕНТ РАЗВИТИЯ",
        "СЕЛЬСКИХ ТЕРРИТОРИЙ",
        "(Депагроразвитие)",
        "",
        "Орликов пер., 1/11, Москва, 107139",
        "Для телеграмм: Москва 84 Минроссельхоз",
        "тел: (495) 607-81-07; факс: (499) 975-31-28,",
        "E-mail: pr.depagrorazv@mcx.ru",
        "",
        "                                                    Главе КФХ Фатихова И.К.",
        "                                                    Фатихову И.К.",
        "                                                    422019 Республика Татарстан,",
        "                                                    Арский район, д. Нижний",
        "                                                    Пшалым, ул. Комсомольская,",
        "                                                    д. 18",
        "",
        "16.01.2025          № 10/28",
        "На № ___________ от ___________",
        "",
        "                    Уважаемый Ильяз Камилевич!",
        "",
    ]
    for paragraph in body:
        lines.append("    " + paragraph)
        lines.append("")
    lines.extend(
        [
            "",
            "Заместитель директора                              Д.Л. Рябухина",
            "",
        ]
    )
    OUT_TXT.write_text("\n".join(lines), encoding="utf-8")


def main():
    body = build_document()
    build_txt(body)
    print(f"DOCX: {OUT_DOCX}")
    print(f"TXT:  {OUT_TXT}")


if __name__ == "__main__":
    main()
