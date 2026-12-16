#!/usr/bin/env python3
"""Build the Thelbridge Materials Acceptance Record for Item 054 from the house template."""

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph

TEMPLATE = "/filesystem/Thelbridge_Materials_Acceptance_Record_TEMPLATE.docx"
OUT = "/filesystem/Thelbridge_Materials_Acceptance_Fill_Compaction_2026-0708.docx"

doc = Document(TEMPLATE)
paras = doc.paragraphs
P = list(paras)

# ---------------------------------------------------------------- helpers

def _new_p_after(cursor_el):
    p = OxmlElement("w:p")
    cursor_el.addnext(p)
    return p


def para(cursor_el, runs, size=10, indent=0.0, hanging=0.0, space_after=4,
         space_before=0, italic=False, color=None, align=None, keep_together=False,
         keep_next=False):
    """Insert a paragraph after cursor_el. runs = str or list of (text, bold) tuples."""
    el = _new_p_after(cursor_el)
    p = Paragraph(el, P[0]._parent)
    pf = p.paragraph_format
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(space_before)
    if indent:
        pf.left_indent = Inches(indent)
    if hanging:
        pf.first_line_indent = Inches(-hanging)
    if align is not None:
        pf.alignment = align
    if keep_together:
        pf.keep_together = True
    if keep_next:
        pf.keep_with_next = True
    if isinstance(runs, str):
        runs = [(runs, False)]
    for text, bold in runs:
        r = p.add_run(text)
        r.font.name = "Calibri"
        r.font.size = Pt(size)
        r.bold = bold
        r.italic = italic
        if color:
            r.font.color.rgb = RGBColor.from_string(color)
        rpr = r._r.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts")
            rpr.insert(0, rf)
        rf.set(qn("w:cs"), "Calibri")
        rf.set(qn("w:hAnsi"), "Calibri")
        rf.set(qn("w:eastAsia"), "Calibri")
    return el


def delete_el(el):
    el.getparent().remove(el)


def set_cell_borders(tbl):
    tblPr = tbl._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + edge)
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), "9C9C9C")
        borders.append(e)
    tblPr.append(borders)


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def table(cursor_el, rows, widths, size=8.5, header=True, align_right=(), flag_col=None):
    """Insert a bordered table after cursor_el. rows = list of lists of strings."""
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    t.autofit = False
    set_cell_borders(t)
    tblPr = t._tbl.tblPr
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tblPr.append(lay)
    tw = OxmlElement("w:tblW")
    tw.set(qn("w:w"), str(int(sum(widths) * 1440)))
    tw.set(qn("w:type"), "dxa")
    tblPr.append(tw)
    for ci, w in enumerate(widths):
        t.columns[ci].width = Inches(w)
    for ri, row in enumerate(rows):
        trPr = t.rows[ri]._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        trPr.append(cs)
        for ci, val in enumerate(row):
            cell = t.cell(ri, ci)
            cell.width = Inches(widths[ci])
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.space_before = Pt(1)
            if ci in align_right and ri > 0:
                p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(str(val))
            r.font.name = "Calibri"
            r.font.size = Pt(size)
            if header and ri == 0:
                r.bold = True
            rpr = r._r.get_or_add_rPr()
            rf = rpr.find(qn("w:rFonts"))
            if rf is None:
                rf = OxmlElement("w:rFonts")
                rpr.insert(0, rf)
            rf.set(qn("w:cs"), "Calibri")
            rf.set(qn("w:hAnsi"), "Calibri")
            if header and ri == 0:
                shade(cell, "EDEDED")
            if flag_col is not None and ri > 0 and ci == flag_col:
                v = str(row[flag_col])
                if v.startswith("FAIL"):
                    shade(cell, "FBE5E5")
                elif v.startswith("PASS"):
                    shade(cell, "E8F1E8")
    # repeat header row on page break
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    trPr.append(th)
    cursor_el.addnext(t._tbl)
    # spacer paragraph after the table
    sp = OxmlElement("w:p")
    t._tbl.addnext(sp)
    Paragraph(sp, P[0]._parent).paragraph_format.space_after = Pt(4)
    return sp


def fill_line(p, label, text, extra_runs=()):
    """Rewrite one of the template header lines (label in bold, value normal)."""
    for r in list(p.runs):
        r._r.getparent().remove(r._r)
    p.paragraph_format.tab_stops.add_tab_stop(Inches(1200 / 1440))
    r = p.add_run(label)
    r.bold = True
    r.font.name = "Calibri"
    r.font.size = Pt(10)
    r2 = p.add_run("\t" + text)
    r2.font.name = "Calibri"
    r2.font.size = Pt(10)
    for t, b in extra_runs:
        r3 = p.add_run(t)
        r3.font.name = "Calibri"
        r3.font.size = Pt(10)
        r3.bold = b


# ---------------------------------------------------------------- header block

fill_line(P[3], "To:",
          "Rachel Marlbeck \u2014 University Program Director, Thornbury State University, "
          "Office of Capital Programs (Owner)")
cc = para(P[3]._p, [("cc:", True),
                    ("\tSteven Kendrow and Marcus Whitfield \u2014 Rowan Bay Constructors, Inc. (Contractor); "
                     "Gregory Nash, PE \u2014 Calloway Braddock Structural Engineers, LLC (EOR); "
                     "Talia Brennard, PE \u2014 Vantree Materials Testing, LLC (Laboratory)", False)],
          space_after=2)
cc_p = Paragraph(cc, P[0]._parent)
cc_p.paragraph_format.tab_stops.add_tab_stop(Inches(1200 / 1440))

fill_line(P[4], "From:",
          "Karen Tarbray \u2014 Materials / QA Reviewer (Item 054 reviewer), "
          "Thelbridge Project Management Services")
fill_line(P[5], "Date:", "07/16/2026")
fill_line(P[6], "Subject:",
          "Materials Acceptance Record \u2014 Verification Register Item 054 \u2014 Block A slab-on-grade "
          "structural fill, Lift 6: Tests FD-14 to FD-17 (Vantree Field Density Report SF-26-0708, tested "
          "07/08/2026, issued 07/09/2026) \u2014 DETERMINATION: REJECTED")

# ---------------------------------------------------------------- 1. PURPOSE

delete_el(P[8]._p)
cur = P[7]._p

cur = para(cur, [
    ("This record closes Verification Register Item 054 (Materials acceptance \u2014 earthwork; reviewer "
     "K. Tarbray; required by 07/20/2026; action item AI-26-04, due 07/16/2026). It records Thelbridge\u2019s "
     "acceptance determination for the engineered structural fill placed by Rowan Bay Constructors, Inc. in "
     "the Block A slab-on-grade fill pad \u2014 six lifts, 06/22/2026 to 07/08/2026, El. 745.0 to "
     "El. 748.6, 11,400 sf, grids B\u2013G / 1\u20135 (RB-FPR-BA-2026 Cover) \u2014 on the strength of the "
     "field density testing of Lift 6 performed 07/08/2026 and reported in Vantree Materials Testing Field "
     "Density Report SF-26-0708 dated 07/09/2026, read with the Contractor\u2019s placement record "
     "RB-FPR-BA-2026.", False)])

cur = para(cur, [
    ("The record answers the two questions posed by Item 054: whether Tests FD-14 through FD-17 satisfy the "
     "compaction requirement of Specification Section 31 20 00 Article 3.4.B, and whether those results "
     "were evaluated against the appropriate laboratory reference compaction standard for this fill. It "
     "also states what must be in hand before anything is built on this fill.", False)])

cur = para(cur, [
    ("Determination in summary: ", False),
    ("REJECTED", True),
    (". Applied at the governing Article 3.4.B limits, the fill fails the moisture criterion at two of the "
     "four test locations (FD-14 and FD-17) and so does not satisfy Article 3.4.B at every test location; "
     "and Report SF-26-0708 is not evaluated against the governing laboratory compaction standard for "
     "Package A structural fill, disposing of the lift on density alone. Lift 6 is not accepted.", False)])

# ---------------------------------------------------------------- 2. DOCUMENTS REVIEWED

delete_el(P[11]._p)
cur = P[10]._p

docs = [
    "Specification Section 31 20 00 \u2014 Earth Moving, Rev.3 dated 03/06/2026, Calloway Braddock Structural "
    "Engineers, LLC (6 pp.).",
    "Vantree Materials Testing, LLC \u2014 Field Density Test Report No. SF-26-0708, In-Place Density and "
    "Moisture \u2014 Compacted Fill (ASTM D6938); date tested 07/08/2026, date issued 07/09/2026 (2 pp.).",
    "Vantree Materials Testing, LLC \u2014 Laboratory Compaction Characteristics of Soil, Modified Proctor, "
    "Report No. VMT-25-0918-P04 dated 09/18/2025; ASTM D1557-12(2021) Method C; sample LWP-PA-SF-2025-01, "
    "Larchwood Pit \u2014 Package A structural fill (4 pp.).",
    "Vantree Materials Testing, LLC \u2014 Laboratory Compaction Characteristics of Soil, Standard Proctor "
    "Curve, ASTM D698 Method A, Report No. VMT-2024-0403-P1B dated 04/03/2024; Wexford Ridge Borrow \u2014 "
    "Phase 1 source (3 pp.) \u2014 the curve of record cited in SF-26-0708 \u00a73.",
    "Rowan Bay Constructors, Inc. \u2014 Fill Placement and Grading Records, Block A Slab-on-Grade, Record "
    "No. RB-FPR-BA-2026, record period 06/22/2026 to 07/08/2026, certified by M. Whitfield, Superintendent, "
    "07/09/2026 (Cover; Daily Placement Log; Notes; Signature).",
    "Thelbridge Review Comment and Verification Register \u2014 Package A (last updated 07/15/2026): Item 054 "
    "and supporting Items 012 and 027; REGISTER, REFERENCE VALUES and SCHEDULE sheets.",
    "RFI Log \u2014 Package A (last updated 07/13/2026): RFI 014 (answered 06/23/2025), RFI 065 (answered "
    "09/22/2025), RFI 079 (answered 10/10/2025), RFI 125 (raised 07/08/2026, open).",
    "Submittal Register \u2014 Package A (last updated 07/13/2026): 31-BR-A (Structural Fill Borrow Source "
    "Qualification), 31-EX-A (Excavation and Backfill Procedures), 31-PR-A (Modified Proctor Test Report "
    "\u2014 Package A Borrow, received 09/12/2025, reviewed 09/22/2025, disposition NET), 31-FL-B (Engineered "
    "Fill Placement Plan \u2014 Block B).",
    "Kelbrook Geotechnical, Inc. \u2014 Geotechnical Investigation Report, Report No. KGI-2024-0417 Rev.2 dated "
    "02/14/2025, \u00a79.5 (pp.18\u201319).",
    "Calloway Braddock Structural Engineers, LLC \u2014 Design Basis Memorandum CB-DBM-001 Rev.2 dated "
    "11/14/2025, \u00a710 (p.10).",
    "Calloway Braddock Structural Engineers, LLC \u2014 Sheet S-201, Foundation Sections and Details, Rev.4 "
    "dated 05/29/2026.",
    "Rowan Bay Constructors, Inc. \u2014 Level-3 Pour Readiness Notification dated 07/14/2026, item (b).",
    "Thelbridge Project Management Services \u2014 Progress Meeting Minutes No. 26 dated 07/10/2026, items "
    "26.3.2 and AI-26-04.",
    "Thelbridge Project Management Services \u2014 Monthly Progress Report No. 14, June 2026 (issued "
    "07/06/2026), \u00a75.3.",
    "Thornbury State University (R. Marlbeck) \u2014 written verification directive dated 07/06/2026: no "
    "permanent work proceeds without Thelbridge written verification.",
]
for i, d in enumerate(docs, start=1):
    cur = para(cur, [("(%s)  " % chr(96 + i), False), (d, False)], indent=0.32, hanging=0.32,
               space_after=2)

cur = para(cur, [
    ("Not produced for this review, and required by the Section ", False),
    ("(see Findings 6, 7, 9 and 10)", True),
    (": Field Density Reports FDR-BA-01 to FDR-BA-05 for Lifts 1\u20135; the subgrade proof-roll acceptance "
     "memorandum TPM-26-063 dated 06/18/2026; the 06/19/2026 test strip record or report; letter TPM-25-079 "
     "and the gradation retest of the north-of-Block C stockpile required by RFI 079; and the nuclear-gauge "
     "operator qualification records.", False)], space_before=4)

# ---------------------------------------------------------------- 3. BASIS OF REVIEW

delete_el(P[14]._p)
cur = P[13]._p

cur = para(cur, [
    ("Character of the work. The material placed in the Block A slab-on-grade fill pad is Structural Fill "
     "within Article 1.3.A (on-site or imported engineered soil placed and compacted in controlled lifts "
     "beneath a slab-on-grade) and the material actually placed is the Placed Material of Article 1.3.E. "
     "The exemption for Common Fill at Article 2.2.A therefore does not apply, and the fill is not excluded "
     "from Article 3.4.B.", False)])

cur = para(cur, [
    ("Acceptance basis used. ", True),
    ("Specification Section 31 20 00 Rev.3, Article 3.4.B: structural fill shall be placed and compacted to "
     "a dry density of not less than 95 percent of the maximum dry density determined by ASTM D1557 Method C "
     "for the placed material, AND shall be placed at a moisture content within \u22121 percent to +2 percent "
     "of the optimum moisture content determined by the same test, with both criteria satisfied "
     "independently at each test location; field density measured by ASTM D6938 nuclear gauge in "
     "direct-transmission mode at one test per 5,000 sf per lift and not fewer than three tests per lift "
     "(Articles 3.4.B and 3.7.A.1). Acceptance is evaluated at each test location independently; failing "
     "tests may not be averaged with adjacent passing tests (Article 3.4.C.3), and no test location may be "
     "accepted on density alone or on moisture alone (Article 3.4.D).", False)])

cur = para(cur, [("Limits the basis produces for this fill", True)], space_before=4, keep_next=True)

rows = [
    ["Parameter", "Governing value", "Acceptance limit (each test location)", "Source"],
    ["Laboratory reference test", "ASTM D1557 Method C (modified effort, 56,000 ft-lbf/ft\u00b3)",
     "\u2014", "Spec 1.2.A.2, 2.1.D; VMT-25-0918-P04 pp.1, 3"],
    ["Maximum dry density, \u03b3d,max (placed material)", "128.4 pcf", "\u2014",
     "VMT-25-0918-P04 \u00a77, p.3"],
    ["Minimum in-place dry density (95% of \u03b3d,max)", "0.95 \u00d7 128.4 pcf",
     "not less than 121.98 pcf (122.0 pcf)", "Spec 3.4.B; VMT-25-0918-P04 \u00a77, p.3"],
    ["Optimum moisture content, wopt", "9.2%", "\u2014", "VMT-25-0918-P04 \u00a77, p.3"],
    ["Moisture content at time of compaction (\u22121% to +2% of wopt)", "9.2% \u2212 1.0 / + 2.0",
     "8.2% to 11.2%", "Spec 3.4.B"],
    ["Test frequency", "1 per 5,000 sf per lift; not fewer than 3 per lift",
     "3 required for the 11,400 sf lift; 4 performed (FD-14 to FD-17)",
     "Spec 3.4.B, 3.7.A.1; RB-FPR-BA-2026"],
    ["Field method", "ASTM D6938, nuclear gauge, direct transmission", "\u2014",
     "Spec 3.4.B; SF-26-0708 \u00a71\u20132"],
    ["Reporting", "within 24 h of testing; per location: D1557 denominators, % compaction, moisture "
     "deviation from optimum, accept/reject against 3.4.B", "\u2014", "Spec 3.7.B"],
    ["Dual criteria / no averaging", "both criteria bind independently",
     "density PASS does not cure moisture FAIL", "Spec 3.4.C.3, 3.4.D"],
]
cur = table(cur, rows, widths=[1.30, 1.55, 1.85, 2.05], align_right=())

cur = para(cur, [("What in the record establishes this basis for this fill", True)], space_before=4, keep_next=True)

basis_items = [
    ("The specification itself. ",
     "Article 1.2.A.2 makes ASTM D1557 the governing laboratory reference for Package A structural fill, "
     "while Article 1.2.A.1 cites ASTM D698 \u201cfor historical borrow characterization only; not the "
     "acceptance basis for Package A structural fill\u201d. Articles 1.3.E, 1.4.C and 2.1.D require the "
     "ASTM D1557 Method C maximum dry density and optimum moisture content of the material actually placed "
     "to be the acceptance denominators, and Article 3.7.B requires each field density report to state them "
     "(Spec 31 20 00 Rev.3 pp.1\u20133, 5)."),
    ("The governing laboratory Proctor on file. ",
     "Vantree Report VMT-25-0918-P04 dated 09/18/2025, ASTM D1557-12(2021) Method C, sample "
     "LWP-PA-SF-2025-01 from the Larchwood Pit Package A structural fill source: maximum dry density "
     "128.4 pcf at optimum moisture content 9.2% (\u00a77, p.3). The report states its purpose as "
     "\u201cEstablish the maximum dry density and optimum moisture content for use as the acceptance basis "
     "for Package A structural fill placement and compaction\u201d (p.1); that the values \u201cconstitute "
     "the laboratory reference values for percent-compaction determinations on Package A structural fill "
     "placed from the Larchwood Pit source\u201d; that the result \u201csupersedes any earlier Proctor "
     "result for structural fill on Package A\u201d; and that \u201cField compaction acceptance shall be "
     "evaluated against these values in accordance with Specification Section 31 20 00, Article 3.4.B\u201d "
     "(p.3). The material tested is USCS SM / SW-SM with 9.4% passing the No. 200 sieve and non-plastic "
     "fines (p.1), satisfying Articles 2.1.A and 2.1.B."),
    ("The accepted submittal. ",
     "Submittal 31-PR-A, \u201cModified Proctor Test Report \u2014 Package A Borrow\u201d (Vantree via Rowan "
     "Bay), received 09/12/2025 and reviewed by Thelbridge (K. Tarbray) on 09/22/2025 with disposition NET "
     "\u2014 no exceptions taken; Verification Register Item 012 was closed on 09/22/2025 on that report."),
    ("The Contract\u2019s answer to the borrow-source question. ",
     "RFI 014, \u201cAcceptance criteria for engineered fill borrow source\u201d, answered 06/23/2025 by "
     "Thelbridge (R. Nimkar): \u201cConfirm D1557 Method C per Spec 31 20 00 Article 3.4.B; laboratory "
     "Proctor result on file.\u201d"),
    ("The EOR\u2019s confirmation of the dual criteria. ",
     "Verification Register Item 027 (raised 03/07/2026, answered by G. Nash, PE 03/13/2026, closed): "
     "Article 3.4.B confirmed \u2014 the density and moisture criteria bind independently."),
    ("The Contractor\u2019s own placement record. ",
     "RB-FPR-BA-2026 (Cover; Notes 5) declares the governing Proctor reference as VMT-25-0918-P04, ASTM "
     "D1557 Method C, \u03b3d,max = 128.4 pcf, wopt = 9.2%, and the compaction acceptance basis as "
     "\u201cSpecification Section 31 20 00, Article 3.4.B\u201d. The basis is therefore not in dispute: the "
     "field density report departs from the basis the Contractor itself recorded and the project accepted."),
    ("Supporting project documents. ",
     "Geotechnical Investigation Report KGI-2024-0417 Rev.2 \u00a79.5 (p.19): \u201cCompaction is to be to "
     "95 percent of the ASTM D1557 (modified Proctor) maximum dry density with a moisture window from "
     "\u22121 percent to +2 percent of the modified Proctor optimum; density and moisture must both be "
     "satisfied for acceptance.\u201d Design Basis Memorandum Rev.2 \u00a710 (p.10) lists the D1557 Modified "
     "Proctor report among the referenced documents; Sheet S-201 Rev.4 directs compaction to Article 3.4.B. "
     "Monthly Progress Report No. 14 \u00a75.3 records acceptance criteria per Spec 31 20 00 and the "
     "applicable laboratory Proctor test on file."),
]
for i, (lead, body) in enumerate(basis_items, start=1):
    cur = para(cur, [("%d.  " % i, False), (lead, True), (body, False)],
               indent=0.32, hanging=0.32, space_after=2)

cur = para(cur, [
    ("What does not establish the basis. ", True),
    ("SF-26-0708 \u00a73 (p.1) reports percent compaction against \u201cASTM D698 Method A (standard "
     "Proctor)\u201d, maximum dry density 118.6 pcf, optimum moisture content 12.1%, curve of record "
     "Vantree Report VMT-2024-0403-P1B dated 04/03/2024. That curve is disqualified on two independent "
     "grounds. First, Article 1.2.A.1 states that D698 is cited for historical borrow characterization only "
     "and is not the acceptance basis for Package A structural fill. Second, the material it characterizes "
     "is neither the placed material nor a Section 2.1 structural fill material: it is Wexford Ridge Borrow "
     "\u2014 Phase 1, a CL-ML silty clay of low plasticity with 68% passing the No. 200 sieve and a "
     "plasticity index of 11 (VMT-2024-0403-P1B p.1), tested for Phase 1 off-site borrow source "
     "characterization (p.3), against the Article 2.1.B limits of not more than 12% passing the No. 200 "
     "sieve and a plasticity index not exceeding 6. Articles 1.4.C and 2.1.D require the denominators to be "
     "those of the material actually placed, and Article 3.7.C makes a lift non-conforming where the ASTM "
     "D1557 Method C denominators used in reporting do not correspond to the material actually placed.",
     False)], space_before=4)

# ---------------------------------------------------------------- 4. FINDINGS

delete_el(P[17]._p)
cur = P[16]._p


def finding(num, lead, body):
    global cur
    cur = para(cur, [("%d.  " % num, False), (lead, True), (body, False)],
               indent=0.32, hanging=0.32, space_after=4)


finding(1, "Lift 6 test coverage and frequency conform. ",
        "Four tests, FD-14 to FD-17, were taken in Lift 6 at El. 748.6 at Block A grids B-3, D-5, F-4 and "
        "G-2 (SF-26-0708 \u00a75, pp.1\u20132). The pad is 11,400 sf and Lift 6 covered the full pad "
        "(RB-FPR-BA-2026 Cover; Daily Placement Log, Lift 6). Article 3.4.B requires one test per 5,000 sf "
        "per lift and Article 3.7.A.1 not fewer than three tests per lift \u2014 three required for this "
        "lift, four performed. The report was issued 07/09/2026 for testing performed 07/08/2026 (SF-26-0708 "
        "cover), within the 24 hours required by Article 3.7.B. Lift 6 was placed at 8 in loose thickness "
        "against the 12 in maximum of Article 3.3.A and received six smooth-drum passes with a pneumatic "
        "follow-pass (Daily Placement Log, Lift 6).")

finding(2, "Test method, gauge and laboratory conform. ",
        "Testing was by ASTM D6938 nuclear gauge in direct-transmission mode at 6 in probe depth with "
        "60-second counts, Troxler Model 3440 S/N 34-047162, annual factory calibration dated 02/06/2026, "
        "with standard counts of 2,478 (density) and 738 (moisture) taken on site on 07/08/2026 before the "
        "first test and within manufacturer tolerance (SF-26-0708 \u00a71 and \u00a72, pp.1\u20132); this "
        "satisfies Article 1.4.B as to gauge calibration and daily standard count and Article 3.4.B as to "
        "method. Vantree is contracted directly to the Owner (SF-26-0708 cover; VMT-25-0918-P04 p.4, note "
        "3), satisfying Article 1.4.A.")

finding(3, "The report evaluates the results against the wrong laboratory standard. ",
        "SF-26-0708 \u00a73 (p.1) states \u201cReference Method: ASTM D698 Method A (standard Proctor)\u201d, "
        "maximum dry density 118.6 pcf, optimum moisture content 12.1%, curve of record VMT-2024-0403-P1B "
        "dated 04/03/2024. For the reasons in Section 3, the governing standard is ASTM D1557 Method C with "
        "\u03b3d,max = 128.4 pcf and wopt = 9.2%. The error is not conservative: the reported percent "
        "compaction values of 105.2, 104.1, 103.6 and 106.3% (SF-26-0708 \u00a75, pp.1\u20132) are computed "
        "on a denominator 8.9 pcf below the governing one and overstate compaction by roughly eight "
        "percentage points. Recomputed on the governing denominator, the same four tests yield 97.2, 96.2, "
        "95.7 and 98.2%. As issued, the report does not satisfy Article 3.7.B, and Article 3.7.C precludes "
        "acceptance of a lift whose ASTM D1557 Method C denominators do not correspond to the material "
        "actually placed.")

finding(4, "The report omits the moisture criterion and passes the lift on density alone. ",
        "Section 4 of SF-26-0708 (p.1) states the requirement as a density requirement only \u2014 "
        "\u201cminimum in-place dry density of the compacted fill shall be not less than 95 percent of the "
        "maximum dry density determined by the reference Proctor\u201d \u2014 with no reference to the "
        "\u22121/+2 percent moisture window. Section 6 (p.2) then disposes: \u201cAll tests exceed the "
        "specified 95 percent of maximum dry density; PASS. The fill placement observed and tested this date "
        "is accepted for density in the area described.\u201d Article 3.4.B requires both criteria; Article "
        "3.4.D provides that no test location shall be accepted on the basis of density alone; and Article "
        "3.7.B requires each report to state the moisture deviation from optimum and the accept/reject "
        "disposition against Article 3.4.B. The report states neither. Its PASS disposition is therefore not "
        "a valid acceptance under Article 3.4.B, whatever denominator is used. The point is live on the "
        "Contractor\u2019s own RFI 125, \u201cInterpretation of moisture criteria on field density report "
        "SF-26-0708\u201d, raised 07/08/2026 and still open at 07/13/2026.")

cur = para(cur, [
    ("5.  Re-evaluation at the governing Article 3.4.B limits ", False),
    ("(ASTM D1557 Method C; \u03b3d,max = 128.4 pcf; wopt = 9.2%; minimum dry density 121.98 pcf; moisture "
     "window 8.2% to 11.2%)", True),
    (".  Two of the four test locations fail on moisture:", False)],
    indent=0.32, hanging=0.32, space_after=4)

rows = [
    ["Test ID", "Elev. (ft) / Grid", "Dry density (pcf)", "% of 128.4 (limit \u2265 95%)",
     "Moisture (%)", "Deviation from 9.2% (limit \u22121.0 to +2.0)", "Determination under Art. 3.4.B"],
    ["FD-14", "748.6 / B-3", "124.8", "97.2%  (density PASS)", "6.1", "\u22123.1  (2.1 below lower bound)",
     "FAIL \u2014 moisture criterion not met"],
    ["FD-15", "748.6 / D-5", "123.5", "96.2%  (density PASS)", "9.8", "+0.6", "PASS \u2014 both criteria met"],
    ["FD-16", "748.6 / F-4", "122.9", "95.7%  (density PASS)", "10.4", "+1.2", "PASS \u2014 both criteria met"],
    ["FD-17", "748.6 / G-2", "126.1", "98.2%  (density PASS)", "5.8", "\u22123.4  (2.4 below lower bound)",
     "FAIL \u2014 moisture criterion not met"],
]
cur = table(cur, rows, widths=[0.58, 0.60, 0.66, 0.82, 0.75, 1.13, 2.21], align_right=(2, 3, 4), flag_col=6)

cur = para(cur, [
    ("Test locations FD-15 (Grid D-5) and FD-16 (Grid F-4) satisfy both criteria of Article 3.4.B as "
     "measured. Test locations FD-14 (Grid B-3) and FD-17 (Grid G-2) fail the moisture criterion; their "
     "passing dry densities do not cure the failure, because Article 3.4.D forbids acceptance on density "
     "alone, and Article 3.4.C.3 forbids averaging the failing tests with the passing ones. It is also to be "
     "noted that the PASS disposition cannot be sustained on any reading of Article 3.4.B: measured against "
     "the 118.6 pcf / 12.1% curve that the report itself used, the moisture window would be 11.1% to 14.1% "
     "and all four measured moisture contents (6.1, 9.8, 10.4 and 5.8%) fall below the lower bound. The "
     "governing D1557 basis fixes which locations must be reworked; it does not change the outcome that the "
     "lift does not pass as reported.", False)])

finding(6, "Placed-material correspondence for the D1557 denominators is not documented. ",
        "The governing Proctor VMT-25-0918-P04 was performed on a five-point bulk composite of Larchwood Pit "
        "\u2014 Package A structural fill sampled 09/10/2025 (p.1), and the report states that the values "
        "are the reference for structural fill \u201cplaced from the Larchwood Pit source\u201d (p.3). The "
        "Block A slab-on-grade fill was placed from the stockpile north of Block C: \u201cBorrow source: "
        "Stockpile north of Block C \u2014 approved for reuse per RFI 079\u201d (RB-FPR-BA-2026 Cover; "
        "Notes 4). RFI 079 was answered 10/10/2025 by Thelbridge (R. Nimkar) \u201cApproved subject to "
        "gradation retest; see letter TPM-25-079\u201d. Neither letter TPM-25-079 nor any gradation retest "
        "of the stockpile material is in the record produced for this review, and no ASTM D1557 Method C "
        "test has been performed on the stockpile material. Under Article 1.4.C, where the placed material "
        "differs materially from the previously characterized borrow a new ASTM D1557 Method C test is "
        "required on the new material before further fill placement is accepted; Article 2.1.B sets the "
        "gradation and plasticity limits for the source (not more than 12% passing the No. 200 sieve, PI "
        "not exceeding 6) and Article 1.5.A.1 the supporting sieve analysis and Atterberg data. Until the "
        "correspondence between the stockpile material and the Larchwood Pit Proctor is established \u2014 "
        "by provenance together with the RFI 079 gradation retest, or by a new D1557 Method C on the "
        "stockpile material \u2014 the 128.4 pcf / 9.2% values are the declared and accepted basis for "
        "Package A structural fill but are not verified as the placed-material basis for this pad, and "
        "Article 3.7.C applies.")

finding(7, "Lifts 1 to 5 are not in the record and their conformity is unverified. ",
        "RB-FPR-BA-2026 records 15 tests under Field Density Reports FDR-BA-01 to FDR-BA-05, three per lift, "
        "and states that each lift was tested by Vantree before the succeeding lift was placed (Notes 6; "
        "Daily Placement Log, Lifts 1\u20135). Those five reports were not produced for this review. The one "
        "report that was produced is evaluated against the disqualified D698 curve, so it cannot be assumed "
        "that the same error was not carried into FDR-BA-01 to FDR-BA-05. Articles 1.6.B and 3.4.A require "
        "each lift to be tested and accepted before the next lift is placed; the finished pad at El. 748.6 "
        "can be accepted only if all six lifts qualify.")

finding(8, "Rework recorded in the log is not matched by retests. ",
        "RB-FPR-BA-2026 itself records moisture-conditioning difficulty on this pad: the water truck was used on "
        "the east half of Lift 2 to bring surface moisture up before rolling (Daily Placement Log, Lift 2); "
        "surface moisture loss between spreading and rolling was noted by the Contractor\u2019s field engineer "
        "on 06/26 and 06/30 (Notes 7); and one rework pass covering approximately 1,500 sf near grid E-4 was "
        "made at Lift 5 for moisture correction on the dry side, with water applied and re-rolled (Daily "
        "Placement Log, Lift 5). The log totals 19 field density tests \u2014 the 15 original tests of Lifts 1 "
        "to 5 and the 4 tests of Lift 6 (Daily Placement Log, Totals) \u2014 so no retest is recorded against "
        "the 1,500 sf reworked at grid E-4, notwithstanding that Note 8 states that rework passes are "
        "\u201ccovered in more detail in the daily field density reports\u201d. Article 3.4.C.2 requires a "
        "reworked area to be retested, with both criteria satisfied on the retest, before the lift is accepted. "
        "The recorded practice is consistent with the dry-side failures at FD-14 and FD-17: the Lift 6 tests "
        "record moisture 2.1 and 2.4 points below the lower bound of the governing window, after placement on "
        "a day of similar conditions and with the same equipment and pass pattern.")

finding(9, "Subgrade acceptance and test-strip records are referenced but not in the file. ",
        "RB-FPR-BA-2026 records the proof-roll of the exposed subgrade on 06/18/2026 with a loaded "
        "tandem-axle dump truck in the presence of Vantree, with written acceptance by Thelbridge under "
        "memorandum TPM-26-063 dated 06/18/2026 (Cover; Notes 2), and a production test strip on 06/19/2026 "
        "at the north end of the pad witnessed by Vantree and Thelbridge establishing six coverage passes "
        "of the CS56B smooth-drum roller with pneumatic follow-pass at 8 in loose lift thickness (Cover; "
        "Notes 3). Article 1.6.A requires the subgrade to be proof-rolled in the presence of the Laboratory "
        "and accepted in writing by the Owner\u2019s Representative Engineer before structural fill is "
        "placed, and Article 3.4.A requires the Contractor-conducted test strip, witnessed by the Laboratory "
        "and the Owner\u2019s Representative Engineer, to demonstrate that Article 3.4.B is met before "
        "general production is authorized. Neither document is in the record produced. The placement "
        "operations recorded are otherwise consistent on their face with Articles 3.3.A and 3.3.D "
        "(8 in loose lifts against a 12 in maximum; no frozen material; water truck used for moisture "
        "conditioning, Lift 2). The Submittal Register carries an Engineered Fill Placement Plan for "
        "Block B only (31-FL-B, Rev.1, 10/05/2025); no placement and compaction plan for the Block A "
        "slab-on-grade pad, identifying lift thickness, compaction equipment and pass pattern, is "
        "recorded on the register as Article 1.5.A.3 requires prior to structural fill placement.")

finding(10, "Nuclear-gauge operator qualification is not documented in the report. ",
        "Article 1.4.B requires nuclear-gauge operators to hold current radiation safety training and to be "
        "documented as competent in ASTM D6938 direct-transmission procedures. SF-26-0708 identifies the "
        "field technician as J. Rennick and is prepared, reviewed and sealed by Vantree personnel including "
        "T. Brennard, PE (p.2), but carries no operator training or competency record. The Laboratory\u2019s "
        "records are to be added to the file.")

finding(11, "Probe depth against lift thickness \u2014 for confirmation by the Laboratory and the EOR. ",
        "The tests were run at a 6 in probe depth (SF-26-0708 \u00a72, p.1) in a lift logged at 7.2 in "
        "compacted thickness (RB-FPR-BA-2026 Cover; Daily Placement Log, Lift 6), so the measured zone is "
        "the upper 6 in of the lift and the lowest approximately 1.2 in is not directly measured by the "
        "in-lift test. Article 3.3.C requires compaction to the density and moisture requirements throughout "
        "the full thickness of the lift. This is recorded for confirmation and is not the basis of the "
        "determination.")

finding(12, "The Contractor\u2019s pour-readiness representation cannot be relied on. ",
        "The Level-3 pour-readiness notification of 07/14/2026 states at item (b): \u201cSlab-on-grade fill "
        "compaction report SF-26-0708 issued 07/09/2026 \u2014 all four tests exceed 95% requirement\u201d. "
        "That statement addresses density only, on the disqualified denominator, and does not represent "
        "compliance with Article 3.4.B. It is to be withdrawn or corrected in writing.")

finding(13, "Record note \u2014 frequency inconsistency on the RFI log (not controlling). ",
        "RFI 065, \u201cField density test frequency requirements\u201d, was answered 09/22/2025 by "
        "Thelbridge (K. Tarbray) as \u201cOne test per 500 sf per lift, plus one at each transition \u2014 "
        "per Spec 31 20 00\u201d. That is not the frequency in the current Section 31 20 00 Rev.3 "
        "(03/06/2026), Articles 3.4.B and 3.7.A.1 of which require one test per 5,000 sf per lift and not "
        "fewer than three per lift; no change to that requirement is recorded on the RFI log. The "
        "specification governs and the frequency actually provided (four tests on an 11,400 sf lift) "
        "conforms. The RFI log entry should be corrected so that the record cannot be misread.")

# ---------------------------------------------------------------- 5. CONCLUSION

delete_el(P[20]._p)
cur = P[19]._p

cur = para(cur, [("Determination: REJECTED.", True)], space_after=4)

cur = para(cur, [
    ("Applied at the Article 3.4.B limits for this fill \u2014 minimum in-place dry density 121.98 pcf "
     "(95% of 128.4 pcf) and moisture content 8.2% to 11.2% (\u22121% to +2% of 9.2%) \u2014 Tests FD-15 "
     "and FD-16 satisfy both criteria at their locations, and Tests FD-14 and FD-17 fail the moisture "
     "criterion. Lift 6 therefore does not satisfy Article 3.4.B at every test location (Articles 3.4.C.3 "
     "and 3.4.D) and is rejected. Field Density Report SF-26-0708 is also rejected as the record of "
     "acceptance for this fill because it is evaluated against ASTM D698 Method A on a 2024 Phase 1 borrow "
     "curve (Articles 1.2.A.1, 1.4.C, 2.1.D, 3.7.B and 3.7.C) and disposes of the lift on density alone "
     "(Article 3.4.D). Verification Register Item 054 is to be annotated REJECTED; it cannot be closed as "
     "accepted on the record as it stands. The Block A slab-on-grade fill pad is not accepted.", False)])

cur = para(cur, [("Action required of the Contractor, the Laboratory and the EOR", True)], space_before=4, keep_next=True)

actions = [
    ("Reissue the Lift 6 field density report. ",
     "The Laboratory is to reissue SF-26-0708 evaluated against the ASTM D1557 Method C denominators of the "
     "material actually placed, stating for each test location the D1557 maximum dry density and optimum "
     "moisture content used, the percent compaction, the moisture deviation from optimum and the "
     "accept/reject disposition against Article 3.4.B, with Section 4 of the report stating both criteria "
     "(Article 3.7.B). The locations already passing (FD-15, FD-16) may carry into the reissued report; the "
     "failing locations do not."),
    ("Rework and retest the failing areas. ",
     "The Contractor is to rework the areas of Lift 6 represented by FD-14 (Grid B-3) and FD-17 (Grid G-2) "
     "\u2014 scarified, moisture-conditioned and recompacted, or removed and replaced, at the "
     "Contractor\u2019s expense \u2014 and the Laboratory is to retest those areas. Both the density and "
     "the moisture criteria must be satisfied on the retest before the lift can be accepted, and failing "
     "tests may not be averaged with adjacent passing tests (Articles 3.4.C.1 to 3.4.C.3 and 3.4.D)."),
    ("Establish placed-material correspondence for the D1557 Proctor. ",
     "The Laboratory is to confirm in writing that the ASTM D1557 Method C denominators correspond to the "
     "material actually placed \u2014 either through the provenance of the north-of-Block C stockpile to "
     "the Larchwood Pit source together with letter TPM-25-079 and the RFI 079 gradation retest (sieve "
     "analysis, not more than 12% passing the No. 200 sieve, PI not exceeding 6, USCS SM or SW-SM; Articles "
     "2.1.A to 2.1.C and 1.5.A.1), or through a new ASTM D1557 Method C test on the stockpile material "
     "(Articles 1.4.C, 2.1.D and 3.7.A.2)."),
    ("Produce the Lift 1 to 5 reports and close out the Lift 5 rework. ",
     "The Contractor is to provide Field Density Reports FDR-BA-01 to FDR-BA-05 (15 tests), with the "
     "Laboratory confirming that each was evaluated against the same ASTM D1557 Method C denominators and "
     "that both criteria were satisfied at every test location (Articles 1.6.B, 3.4.A and 3.7.B), together "
     "with the retest of the approximately 1,500 sf reworked for moisture correction near grid E-4 in Lift 5 "
     "on 06/30/2026 (Article 3.4.C.2)."),
    ("File the subgrade, test-strip and placement-plan records. ",
     "The Contractor is to provide the subgrade proof-roll acceptance memorandum TPM-26-063 dated 06/18/2026, "
     "the 06/19/2026 test strip record witnessed by the Laboratory and Thelbridge, and the Block A "
     "slab-on-grade fill placement and compaction plan identifying lift thickness, compaction equipment and "
     "pass pattern (Articles 1.6.A, 3.2.B, 3.4.A and 1.5.A.3)."),
    ("Complete the Laboratory qualification and method records. ",
     "The Laboratory is to provide the nuclear-gauge operator\u2019s current radiation safety training and "
     "ASTM D6938 direct-transmission competency records for the 07/08/2026 testing, the 07/08/2026 standard "
     "count record, and written confirmation that the 6 in probe depth is adequate for the 7.2 in compacted "
     "lift thickness (Articles 1.4.B and 3.3.C)."),
    ("Correct the Contractor\u2019s representations and close the open RFI. ",
     "The Contractor is to withdraw or correct item (b) of the 07/14/2026 pour-readiness notification; RFI "
     "125 is to be closed on the reissued report; and the RFI 065 frequency entry is to be corrected on the "
     "RFI log."),
]
for i, (lead, body) in enumerate(actions, start=1):
    cur = para(cur, [("%d.  " % i, False), (lead, True), (body, False)],
               indent=0.32, hanging=0.32, space_after=3)

cur = para(cur, [("What must be in hand before anything is built on this fill", True)], space_before=4, keep_next=True)

cur = para(cur, [
    ("No capillary break course (Article 2.3), slab-on-grade construction and no other load or operation may "
     "be placed on the Block A slab-on-grade pad until all of the following are in hand and Thelbridge has "
     "issued its written release of Item 054:", False)], space_after=3)

must = [
    "Reissued Lift 6 field density report by the Laboratory, evaluated against the ASTM D1557 Method C "
    "denominators of the material actually placed, with moisture deviation from optimum and a per-location "
    "disposition against Article 3.4.B (Article 3.7.B).",
    "Passing retests by the Laboratory at the reworked FD-14 (Grid B-3) and FD-17 (Grid G-2) areas, with "
    "both criteria satisfied and no averaging with passing tests (Articles 3.4.C.1 to 3.4.C.3, 3.4.D).",
    "Written confirmation from the Laboratory that the D1557 Method C denominators correspond to the material "
    "actually placed, supported by letter TPM-25-079 and the RFI 079 gradation retest or by a new D1557 "
    "Method C on the stockpile material (Articles 1.4.C, 2.1.B, 2.1.D, 3.7.C).",
    "Field Density Reports FDR-BA-01 to FDR-BA-05 for Lifts 1 to 5, confirmed as evaluated against the same "
    "D1557 Method C denominators with both criteria satisfied at every test location, and the retest of the "
    "Lift 5 rework near grid E-4 (Articles 1.6.B, 3.4.A, 3.4.C.2).",
    "Subgrade proof-roll acceptance memorandum TPM-26-063 (06/18/2026) and the 06/19/2026 test strip record "
    "(Articles 1.6.A, 3.2.B, 3.4.A).",
    "Nuclear-gauge operator training and D6938 competency records, the 07/08/2026 standard-count record, and "
    "the Laboratory\u2019s confirmation on probe depth against lift thickness (Articles 1.4.B, 3.3.C).",
    "Thelbridge\u2019s written verification releasing Item 054, and the register annotated REJECTED until "
    "the above is complete.",
]
for i, m in enumerate(must, start=1):
    cur = para(cur, [("(%s)  " % chr(96 + i), False), (m, False)], indent=0.32, hanging=0.32, space_after=2)

last_content = cur = para(cur, [
    ("Until that is complete the pad is to be protected from construction traffic, precipitation and "
     "disturbance, and no area disturbed or softened may be covered without rework and retest at the "
     "Contractor\u2019s expense (Article 3.8.A). This record addresses Verification Register Item 054 only; "
     "it does not by itself release the 07/22/2026 Level-3 hold-point or dispose of the other open "
     "Package A items. The Owner\u2019s directive of 07/06/2026 remains in force: no permanent work "
     "proceeds until Thelbridge has issued a written verification.", False)], space_before=4)

# ---------------------------------------------------------------- signature block

for r in list(P[23].runs):
    r._r.getparent().remove(r._r)
r = P[23].add_run("Karen Tarbray")
r.font.name = "Calibri"; r.font.size = Pt(10)

for r in list(P[24].runs):
    r._r.getparent().remove(r._r)
r = P[24].add_run("Materials / QA Reviewer \u2014 Verification Register Item 054 reviewer")
r.font.name = "Calibri"; r.font.size = Pt(10)

for r in list(P[26].runs):
    r._r.getparent().remove(r._r)
r = P[26].add_run("Date:  07/16/2026")
r.font.name = "Calibri"; r.font.size = Pt(10)

cur = para(P[26]._p, [
    ("Register action: Item 054 \u2014 REJECTED. To be annotated on the Thelbridge Verification Register by "
     "A. Vance, Project Engineer (Structural/Geotechnical), with the verification letter issued to the Owner "
     "and copied to the Contractor, EOR and Laboratory.", False)], size=9, color="595959", space_before=6)

# ---------------------------------------------------------------- properties

# keep the closing paragraph and the signature block on one page
Paragraph(last_content, P[0]._parent).paragraph_format.keep_with_next = True
for i in (22, 23, 24, 25, 26):
    P[i].paragraph_format.keep_with_next = True

cp = doc.core_properties
cp.title = "Materials Acceptance Record \u2014 Item 054 \u2014 Block A slab-on-grade fill compaction (SF-26-0708)"
cp.author = "Karen Tarbray"
cp.last_modified_by = "Karen Tarbray"
cp.subject = "Birchwood Village Expansion \u2014 Package A \u2014 Verification Register Item 054"
cp.comments = ("Thelbridge Project Management Services \u2014 materials acceptance record. Determination: "
               "REJECTED \u2014 ASTM D1557 Method C limits 121.98 pcf / 8.2\u201311.2%; FD-14 and FD-17 fail "
               "the moisture criterion.")

doc.save(OUT)
print("saved", OUT)
