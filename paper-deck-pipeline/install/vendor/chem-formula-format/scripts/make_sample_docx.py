#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成一份用于测试/演示的 .docx，内含各种化学式写法。"""
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

SAMPLES = [
    "The catalyst SnO2 and Ti4O7 were compared at 300 K.",
    "CO2 hydrogenation over Cu/ZnO/Al2O3 produced CH3OH and H2O.",
    "Nitrate (NO3-) and sulfate (SO42-) were the dominant anions.",
    "Fe3+ was reduced to Fe2+, while Cu2+ stayed unchanged.",
    "CuSO4·5H2O was calcined at 400 °C for 4 h.",
    "The precursor Ru0.3Ti0.7O2 showed higher activity than Cr2O72- treated samples.",
    "NH4+ and HCO3- concentrations, plus PO43- and Fe(CN)63- complexes.",
    "Existing unicode: CO₂, NO₃⁻, and H₂O should be normalized too.",
    "No chemistry here: pH 7, 10 wt% loading, Fig. 3a, sample #12.",
]


def main(path: str) -> None:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(11)

    doc.add_heading("Chemical formula formatting test", level=1)
    for line in SAMPLES:
        doc.add_paragraph(line)

    # 混排：加粗/斜体 run 里也含化学式，验证不会破坏原有格式
    p = doc.add_paragraph()
    r1 = p.add_run("Bold part: ")
    r1.bold = True
    r2 = p.add_run("CO2 uptake")
    r2.bold = True
    r2.italic = True
    p.add_run(" and plain NaHCO3 follow.")

    # 表格里也要处理
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Species"
    table.cell(0, 1).text = "Concentration"
    table.cell(1, 0).text = "NO3-"
    table.cell(1, 1).text = "1.2 mM"

    doc.save(path)
    print(f"[ok] sample written: {path}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sample_in.docx")
