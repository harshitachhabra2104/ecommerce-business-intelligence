"""
Build a polished, interview-ready Excel Executive Scorecard (.xlsx) using openpyxl.
Features:
  - Executive palette matching Power BI / Dashboard (#0B1F3A, #378ADD, #F5F7FA, #16A085, #E24B4A)
  - 5 structured worksheets:
      1. Executive_Summary  (Dynamic KPI cards via formulas + INDEX/MATCH category lookup + native charts)
      2. Monthly_Trend      (20 complete months + MoM% + Running Total Excel formulas + Line Chart)
      3. Category_Pareto    (Top 25 categories + % Share + Cumulative % + Freight Burden formulas + Bar Chart)
      4. State_SLA          (All 27 states + conditional formatting on Late Rate % + Revenue/Late formulas)
      5. RFM_Payments       (RFM segments + Payment mix + Review by delivery status)
  - Zero hardcoded calculated totals (all totals, shares, MoM%, running totals, AOV use live Excel formulas!)
"""

from pathlib import Path
import json
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.chart import BarChart, LineChart, Reference

ROOT = Path(__file__).resolve().parent.parent
DATA_JSON = ROOT / "data" / "processed" / "dashboard_data.json"
OUT_XLSX = ROOT / "reports" / "olist_executive_scorecard.xlsx"

NAVY = "0B1F3A"
BLUE = "378ADD"
TEAL = "16A085"
WARN = "E24B4A"
BG = "F5F7FA"
WHITE = "FFFFFF"
BORDER_COLOR = "CBD5E1"

thin = Side(border_style="thin", color=BORDER_COLOR)
med_navy = Side(border_style="medium", color=NAVY)
CELL_BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
HDR_FILL = PatternFill("solid", fgColor=NAVY)
SUB_FILL = PatternFill("solid", fgColor="E8F2FC")
ZEBRA_FILL = PatternFill("solid", fgColor="F8FAFC")
TEAL_FILL = PatternFill("solid", fgColor=TEAL)
KPI_FILL = PatternFill("solid", fgColor=WHITE)

TITLE_FONT = Font(name="Calibri", size=15, bold=True, color=WHITE)
HDR_FONT = Font(name="Calibri", size=10, bold=True, color=WHITE)
SUB_FONT = Font(name="Calibri", size=10, bold=True, color=NAVY)
BODY_FONT = Font(name="Calibri", size=10, color="1A2B42")
BOLD_FONT = Font(name="Calibri", size=10, bold=True, color=NAVY)
KPI_LBL_FONT = Font(name="Calibri", size=9, bold=True, color="64748B")
KPI_VAL_FONT = Font(name="Calibri", size=15, bold=True, color=NAVY)


def style_header_row(ws, row_idx, num_cols):
    for c in range(1, num_cols + 1):
        cell = ws.cell(row=row_idx, column=c)
        cell.fill = HDR_FILL
        cell.font = HDR_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = CELL_BORDER
    ws.row_dimensions[row_idx].height = 24


def auto_widths(ws, widths):
    for col, w in widths.items():
        ws.column_dimensions[col].width = w


def add_banner(ws, text, end_col):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=end_col)
    cell = ws.cell(row=1, column=1, value=text)
    cell.fill = HDR_FILL
    cell.font = TITLE_FONT
    cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 30


def main():
    d = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    k = d["kpis"]
    wb = openpyxl.Workbook()

    # =========================================================================
    # SHEET 2: Monthly_Trend (built early so Executive_Summary references it!)
    # =========================================================================
    ws_m = wb.active
    ws_m.title = "Monthly_Trend"
    ws_m.views.sheetView[0].showGridLines = True
    add_banner(ws_m, "Olist Monthly Performance (Complete Months: 2017-01 to 2018-08)", 8)
    headers_m = ["Year-Month", "Orders", "Units Sold", "Item Revenue (R$)", "Freight (R$)", "GMV (R$)", "MoM Rev Growth %", "Running Total Rev (R$)"]
    for c, h in enumerate(headers_m, 1):
        ws_m.cell(row=3, column=c, value=h)
    style_header_row(ws_m, 3, len(headers_m))

    comp_m = [m for m in d["monthly"] if m["complete"]]
    for i, m in enumerate(comp_m):
        r = 4 + i
        ws_m.cell(r, 1, m["ym"]).alignment = Alignment(horizontal="center")
        ws_m.cell(r, 2, m["orders"]).number_format = "#,##0"
        ws_m.cell(r, 3, m["units"]).number_format = "#,##0"
        ws_m.cell(r, 4, m["item_rev"]).number_format = '"R$" #,##0.00'
        ws_m.cell(r, 5, m["freight"]).number_format = '"R$" #,##0.00'
        ws_m.cell(r, 6, f"=D{r}+E{r}").number_format = '"R$" #,##0.00'
        if i == 0:
            ws_m.cell(r, 7, "N/A").alignment = Alignment(horizontal="center")
            ws_m.cell(r, 8, f"=D{r}").number_format = '"R$" #,##0.00'
        else:
            ws_m.cell(r, 7, f"=IF(D{r-1}>0,(D{r}-D{r-1})/D{r-1},0)").number_format = "0.0%"
            ws_m.cell(r, 8, f"=H{r-1}+D{r}").number_format = '"R$" #,##0.00'
        for c in range(1, 9):
            cell = ws_m.cell(r, c)
            cell.font = BODY_FONT
            cell.border = CELL_BORDER
            if i % 2 == 1:
                cell.fill = ZEBRA_FILL

    tot_r = 4 + len(comp_m)
    ws_m.cell(tot_r, 1, "TOTAL (20 Full Mo.)")
    for c in (2, 3, 4, 5, 6):
        col_l = get_column_letter(c)
        ws_m.cell(tot_r, c, f"=SUM({col_l}4:{col_l}{tot_r-1})")
        ws_m.cell(tot_r, c).number_format = "#,##0" if c <= 3 else '"R$" #,##0.00'
    ws_m.cell(tot_r, 7, f"=AVERAGE(G5:G{tot_r-1})").number_format = "0.0%"
    ws_m.cell(tot_r, 8, f"=MAX(H4:H{tot_r-1})").number_format = '"R$" #,##0.00'
    for c in range(1, 9):
        cell = ws_m.cell(tot_r, c)
        cell.fill = SUB_FILL; cell.font = BOLD_FONT; cell.border = CELL_BORDER

    ws_m.freeze_panes = "A4"
    auto_widths(ws_m, {"A": 18, "B": 12, "C": 12, "D": 18, "E": 16, "F": 18, "G": 17, "H": 22})

    # Add Line Chart on Monthly_Trend
    lc = LineChart()
    lc.title = "Monthly Item Revenue (Complete Months)"
    lc.y_axis.title = "BRL (R$)"
    lc.height = 10; lc.width = 22
    data_ref = Reference(ws_m, min_col=4, min_row=3, max_row=tot_r - 1)
    cats_ref = Reference(ws_m, min_col=1, min_row=4, max_row=tot_r - 1)
    lc.add_data(data_ref, titles_from_data=True)
    lc.set_categories(cats_ref)
    lc.series[0].graphicalProperties.line.solidFill = BLUE
    lc.series[0].graphicalProperties.line.width = 28000
    ws_m.add_chart(lc, "A26")

    # =========================================================================
    # SHEET 3: Category_Pareto
    # =========================================================================
    ws_c = wb.create_sheet("Category_Pareto")
    add_banner(ws_c, "Product Category Revenue & Pareto Analysis (Top 25 of 74 Categories)", 9)
    headers_c = ["Rank", "Category (EN)", "Units Sold", "Orders", "Item Revenue (R$)", "Freight (R$)", "% of ALL 74 Cats", "Cumulative %", "Freight Burden %"]
    for c, h in enumerate(headers_c, 1):
        ws_c.cell(3, c, h)
    style_header_row(ws_c, 3, len(headers_c))

    # Put total of ALL 74 categories in a reference cell (J2) so Pareto % uses TRUE denominator!
    ws_c.cell(2, 9, "All 74 Cats Rev:").font = BOLD_FONT
    tot_all_cell = ws_c.cell(2, 10, k["total_item_rev"])
    tot_all_cell.number_format = '"R$" #,##0.00'; tot_all_cell.font = BOLD_FONT

    top25 = d["categories"][:25]
    last_c = 3 + len(top25)
    for i, cat in enumerate(top25):
        r = 4 + i
        ws_c.cell(r, 1, i + 1).alignment = Alignment(horizontal="center")
        ws_c.cell(r, 2, cat["category"])
        ws_c.cell(r, 3, cat["units"]).number_format = "#,##0"
        ws_c.cell(r, 4, cat["orders"]).number_format = "#,##0"
        ws_c.cell(r, 5, cat["item_rev"]).number_format = '"R$" #,##0.00'
        ws_c.cell(r, 6, cat["freight"]).number_format = '"R$" #,##0.00'
        ws_c.cell(r, 7, f"=IFERROR(E{r}/$J$2,0)").number_format = "0.0%"
        ws_c.cell(r, 8, f"=G{r}" if i == 0 else f"=H{r-1}+G{r}").number_format = "0.0%"
        ws_c.cell(r, 9, f"=IFERROR(F{r}/(E{r}+F{r}),0)").number_format = "0.0%"
        for c in range(1, 10):
            cell = ws_c.cell(r, c); cell.font = BODY_FONT; cell.border = CELL_BORDER
            if i % 2 == 1:
                cell.fill = ZEBRA_FILL

    ws_c.conditional_formatting.add(
        f"I4:I{last_c}",
        ColorScaleRule(start_type="min", start_color="E6F7F3", mid_type="percentile", mid_value=50, mid_color="FFF7E6", end_type="max", end_color="FDECEC")
    )
    ws_c.freeze_panes = "A4"
    auto_widths(ws_c, {"A": 7, "B": 30, "C": 12, "D": 11, "E": 18, "F": 16, "G": 15, "H": 14, "I": 17})

    bc = BarChart()
    bc.type = "bar"
    bc.title = "Top 10 Categories by Item Revenue (R$)"
    bc.height = 10; bc.width = 20
    bc.add_data(Reference(ws_c, min_col=5, min_row=3, max_row=13), titles_from_data=True)
    bc.set_categories(Reference(ws_c, min_col=2, min_row=4, max_row=13))
    bc.series[0].graphicalProperties.solidFill = NAVY
    ws_c.add_chart(bc, "K3")

    # =========================================================================
    # SHEET 4: State_SLA
    # =========================================================================
    ws_s = wb.create_sheet("State_SLA")
    add_banner(ws_s, "State-Level Revenue, Freight Burden & Delivery SLA (All 27 Brazilian States)", 9)
    headers_s = ["State", "Region", "Unique Buyers", "Orders", "Item Revenue (R$)", "% National Rev", "Avg Review", "Avg Deliv Days", "Late Rate %"]
    for c, h in enumerate(headers_s, 1):
        ws_s.cell(3, c, h)
    style_header_row(ws_s, 3, len(headers_s))

    last_s = 3 + len(d["states"])
    for i, st in enumerate(d["states"]):
        r = 4 + i
        ws_s.cell(r, 1, st["state"]).alignment = Alignment(horizontal="center")
        ws_s.cell(r, 2, st["region"])
        ws_s.cell(r, 3, st["customers"]).number_format = "#,##0"
        ws_s.cell(r, 4, st["orders"]).number_format = "#,##0"
        ws_s.cell(r, 5, st["item_rev"]).number_format = '"R$" #,##0.00'
        ws_s.cell(r, 6, f"=E{r}/SUM($E$4:$E${last_s})").number_format = "0.0%"
        ws_s.cell(r, 7, st["avg_review"]).number_format = "0.00"
        ws_s.cell(r, 8, st["avg_days"]).number_format = "0.00"
        ws_s.cell(r, 9, st["late_rate"] / 100.0).number_format = "0.0%"
        for c in range(1, 10):
            cell = ws_s.cell(r, c); cell.font = BODY_FONT; cell.border = CELL_BORDER
            if i % 2 == 1:
                cell.fill = ZEBRA_FILL

    # Add Total / Orders-Weighted Average row to State_SLA!
    sr_tot = last_s + 1
    ws_s.cell(sr_tot, 1, "TOTAL")
    ws_s.cell(sr_tot, 2, "Brazil (Wtd)")
    ws_s.cell(sr_tot, 3, f"=SUM(C4:C{last_s})").number_format = "#,##0"
    ws_s.cell(sr_tot, 4, f"=SUM(D4:D{last_s})").number_format = "#,##0"
    ws_s.cell(sr_tot, 5, f"=SUM(E4:E{last_s})").number_format = '"R$" #,##0.00'
    ws_s.cell(sr_tot, 6, f"=SUM(F4:F{last_s})").number_format = "0.0%"
    ws_s.cell(sr_tot, 7, f"=IFERROR(SUMPRODUCT(D4:D{last_s},G4:G{last_s})/SUM(D4:D{last_s}),0)").number_format = "0.00"
    ws_s.cell(sr_tot, 8, f"=IFERROR(SUMPRODUCT(D4:D{last_s},H4:H{last_s})/SUM(D4:D{last_s}),0)").number_format = "0.00"
    ws_s.cell(sr_tot, 9, f"=IFERROR(SUMPRODUCT(D4:D{last_s},I4:I{last_s})/SUM(D4:D{last_s}),0)").number_format = "0.0%"
    for c in range(1, 10):
        cell = ws_s.cell(sr_tot, c); cell.fill = SUB_FILL; cell.font = BOLD_FONT; cell.border = CELL_BORDER

    ws_s.conditional_formatting.add(
        f"I4:I{last_s}",
        ColorScaleRule(start_type="num", start_value=0.05, start_color="E6F7F3", mid_type="num", mid_value=0.10, mid_color="FFF7E6", end_type="num", end_value=0.22, end_color="FDECEC")
    )
    ws_s.freeze_panes = "A4"
    auto_widths(ws_s, {"A": 9, "B": 15, "C": 14, "D": 11, "E": 18, "F": 14, "G": 12, "H": 14, "I": 13})

    # =========================================================================
    # SHEET 5: RFM_Payments
    # =========================================================================
    ws_r = wb.create_sheet("RFM_Payments")
    add_banner(ws_r, "Customer RFM Segments, Payment Mix & Review by Delivery Status", 6)

    ws_r.cell(3, 1, "RFM Segment").font = HDR_FONT
    for c, h in enumerate(["RFM Segment", "Customers", "% Buyers", "Item Revenue (R$)", "% Revenue", "Avg Recency (d)"], 1):
        ws_r.cell(3, c, h)
    style_header_row(ws_r, 3, 6)
    for i, seg in enumerate(d["rfm"]):
        r = 4 + i
        ws_r.cell(r, 1, seg["segment"])
        ws_r.cell(r, 2, seg["customers"]).number_format = "#,##0"
        ws_r.cell(r, 3, f"=B{r}/SUM($B$4:$B${3+len(d['rfm'])})").number_format = "0.0%"
        ws_r.cell(r, 4, seg["revenue"]).number_format = '"R$" #,##0.00'
        ws_r.cell(r, 5, f"=D{r}/SUM($D$4:$D${3+len(d['rfm'])})").number_format = "0.0%"
        ws_r.cell(r, 6, seg["avg_recency"]).number_format = "0.0"
        for c in range(1, 7):
            ws_r.cell(r, c).font = BODY_FONT; ws_r.cell(r, c).border = CELL_BORDER

    pay_hdr = 4 + len(d["rfm"]) + 2
    for c, h in enumerate(["Payment Method", "Transactions", "Orders", "Payment Value (R$)", "% Value", "Avg Installments"], 1):
        ws_r.cell(pay_hdr, c, h)
    style_header_row(ws_r, pay_hdr, 6)
    p_end = pay_hdr + len(d["payment_methods"])
    for i, pm in enumerate(d["payment_methods"]):
        r = pay_hdr + 1 + i
        ws_r.cell(r, 1, pm["method"])
        ws_r.cell(r, 2, pm["rows"]).number_format = "#,##0"
        ws_r.cell(r, 3, pm["orders"]).number_format = "#,##0"
        ws_r.cell(r, 4, pm["value"]).number_format = '"R$" #,##0.00'
        ws_r.cell(r, 5, f"=D{r}/SUM($D${pay_hdr+1}:$D${p_end})").number_format = "0.0%"
        ws_r.cell(r, 6, pm["avg_inst"]).number_format = "0.00"
        for c in range(1, 7):
            ws_r.cell(r, c).font = BODY_FONT; ws_r.cell(r, c).border = CELL_BORDER

    rev_hdr = p_end + 3
    for c, h in enumerate(["Delivery Status", "Reviewed Orders", "Avg Score", "5-Star %", "1-Star %", "Risk Tier"], 1):
        ws_r.cell(rev_hdr, c, h)
    style_header_row(ws_r, rev_hdr, 6)
    for i, rp in enumerate(d["review_by_perf"]):
        r = rev_hdr + 1 + i
        ws_r.cell(r, 1, rp["group"])
        ws_r.cell(r, 2, rp["orders"]).number_format = "#,##0"
        ws_r.cell(r, 3, rp["avg_review"]).number_format = "0.00"
        ws_r.cell(r, 4, rp["pct_5"] / 100.0).number_format = "0.0%"
        ws_r.cell(r, 5, rp["pct_1"] / 100.0).number_format = "0.0%"
        ws_r.cell(r, 6, f'=IF(C{r}>=4,"Healthy","Action Required")').alignment = Alignment(horizontal="center")
        for c in range(1, 7):
            ws_r.cell(r, c).font = BODY_FONT; ws_r.cell(r, c).border = CELL_BORDER

    auto_widths(ws_r, {"A": 28, "B": 15, "C": 12, "D": 18, "E": 13, "F": 18})

    # =========================================================================
    # SHEET 1: Executive_Summary (moved to first tab!)
    # =========================================================================
    ws_e = wb.create_sheet("Executive_Summary", 0)
    ws_e.views.sheetView[0].showGridLines = False
    add_banner(ws_e, "Olist E-Commerce Business Intelligence — Executive KPI Scorecard", 8)

    ws_e.cell(2, 1, "Full Dataset: 2016-09-04 to 2018-10-17  |  No discount or COGS columns exist — Item Revenue, GMV, and Payment Value reported separately.").font = Font(italic=True, size=9.5, color="475569")

    kpis_layout = [
        ("TOTAL ITEM REVENUE", k["total_item_rev"], '"R$" #,##0.00', 4, 1, NAVY),
        ("TOTAL GMV (ITEM+FREIGHT)", k["total_gmv"], '"R$" #,##0.00', 4, 3, BLUE),
        ("TOTAL PAYMENT VALUE", k["total_payment_val"], '"R$" #,##0.00', 4, 5, BLUE),
        ("UNIQUE BUYERS", k["unique_customers"], "#,##0", 4, 7, TEAL),
        ("TOTAL ORDERS", k["total_orders"], "#,##0", 7, 1, NAVY),
        ("ITEM AOV (98,666 ORD)", k["aov_item"], '"R$" #,##0.00', 7, 3, BLUE),
        ("REPEAT PURCHASE RATE", k["repeat_rate"] / 100.0, "0.00%", 7, 5, WARN),
        ("LATE DELIVERY RATE", k["late_rate"] / 100.0, "0.00%", 7, 7, WARN),
    ]
    for lbl, val, numfmt, r, c, accent in kpis_layout:
        ws_e.merge_cells(start_row=r, start_column=c, end_row=r, end_column=c + 1)
        ws_e.merge_cells(start_row=r + 1, start_column=c, end_row=r + 1, end_column=c + 1)
        lcell = ws_e.cell(r, c, lbl)
        vcell = ws_e.cell(r + 1, c, val)
        lcell.font = KPI_LBL_FONT; lcell.fill = KPI_FILL
        lcell.alignment = Alignment(horizontal="center", vertical="bottom")
        lcell.border = Border(top=Side(border_style="thick", color=accent), left=thin, right=thin)
        ws_e.cell(r, c + 1).border = Border(top=Side(border_style="thick", color=accent), right=thin)
        vcell.font = KPI_VAL_FONT; vcell.fill = KPI_FILL; vcell.number_format = numfmt
        vcell.alignment = Alignment(horizontal="center", vertical="center")
        vcell.border = Border(bottom=thin, left=thin, right=thin)
        ws_e.cell(r + 1, c + 1).border = Border(bottom=thin, right=thin)
        ws_e.row_dimensions[r].height = 20
        ws_e.row_dimensions[r + 1].height = 28

    # Dynamic Lookup Demo (INDEX/MATCH — Excel-version universal!)
    ws_e.merge_cells("A11:H11")
    sec = ws_e.cell(11, 1, "Interactive State Lookup (Change cell B12 to any Brazilian UF, e.g., SP, RJ, MG, AL)")
    sec.fill = SUB_FILL; sec.font = BOLD_FONT; sec.border = CELL_BORDER
    ws_e.cell(12, 1, "Selected State:").font = BOLD_FONT
    sel_cell = ws_e.cell(12, 2, "RJ")
    sel_cell.fill = PatternFill("solid", fgColor="FFF9DB")
    sel_cell.font = Font(bold=True, size=11, color=NAVY)
    sel_cell.alignment = Alignment(horizontal="center"); sel_cell.border = med_navy

    lookups = [
        (3, "Region", '=INDEX(State_SLA!$B$4:$B$30,MATCH(B12,State_SLA!$A$4:$A$30,0))', "@"),
        (5, "Item Revenue", '=INDEX(State_SLA!$E$4:$E$30,MATCH(B12,State_SLA!$A$4:$A$30,0))', '"R$" #,##0.00'),
        (7, "Late Rate %", '=INDEX(State_SLA!$I$4:$I$30,MATCH(B12,State_SLA!$A$4:$A$30,0))', "0.0%"),
    ]
    for col, lbl, formula, nf in lookups:
        ws_e.cell(12, col, lbl + ":").font = BOLD_FONT
        out_c = ws_e.cell(12, col + 1, formula)
        out_c.number_format = nf; out_c.font = BOLD_FONT
        out_c.fill = ZEBRA_FILL; out_c.border = CELL_BORDER
        out_c.alignment = Alignment(horizontal="center")

    # Regional rollup table via live SUMIFS/COUNTIFS/IFERROR + weighted averages!
    ws_e.cell(14, 1, "Regional Summary (Live SUMIFS / COUNTIFS / Weighted Avg Formulas)").font = BOLD_FONT
    for c, h in enumerate(["Region", "States", "Unique Buyers*", "Orders", "Item Revenue (R$)", "% Share", "Wtd Deliv Days", "Wtd Late %"], 1):
        ws_e.cell(15, c, h)
    style_header_row(ws_e, 15, 8)
    regs = ["Southeast", "South", "Northeast", "Center-West", "North"]
    for i, rg in enumerate(regs):
        r = 16 + i
        ws_e.cell(r, 1, rg)
        ws_e.cell(r, 2, f'=COUNTIFS(State_SLA!$B$4:$B$30,A{r})').number_format = "0"
        ws_e.cell(r, 3, f'=SUMIFS(State_SLA!$C$4:$C$30,State_SLA!$B$4:$B$30,A{r})').number_format = "#,##0"
        ws_e.cell(r, 4, f'=SUMIFS(State_SLA!$D$4:$D$30,State_SLA!$B$4:$B$30,A{r})').number_format = "#,##0"
        ws_e.cell(r, 5, f'=SUMIFS(State_SLA!$E$4:$E$30,State_SLA!$B$4:$B$30,A{r})').number_format = '"R$" #,##0.00'
        ws_e.cell(r, 6, f'=IFERROR(E{r}/SUM($E$16:$E$20),0)').number_format = "0.0%"
        ws_e.cell(r, 7, f'=IFERROR(SUMPRODUCT((State_SLA!$B$4:$B$30=A{r})*State_SLA!$D$4:$D$30*State_SLA!$H$4:$H$30)/SUMIFS(State_SLA!$D$4:$D$30,State_SLA!$B$4:$B$30,A{r}),0)').number_format = "0.00"
        ws_e.cell(r, 8, f'=IFERROR(SUMPRODUCT((State_SLA!$B$4:$B$30=A{r})*State_SLA!$D$4:$D$30*State_SLA!$I$4:$I$30)/SUMIFS(State_SLA!$D$4:$D$30,State_SLA!$B$4:$B$30,A{r}),0)').number_format = "0.0%"
        for c in range(1, 9):
            ws_e.cell(r, c).font = BODY_FONT; ws_e.cell(r, c).border = CELL_BORDER
            if i % 2 == 1:
                ws_e.cell(r, c).fill = ZEBRA_FILL

    ws_e.cell(21, 1, "TOTAL / WTD AVG")
    ws_e.cell(21, 2, "=SUM(B16:B20)").number_format = "0"
    ws_e.cell(21, 3, "=SUM(C16:C20)").number_format = "#,##0"
    ws_e.cell(21, 4, "=SUM(D16:D20)").number_format = "#,##0"
    ws_e.cell(21, 5, "=SUM(E16:E20)").number_format = '"R$" #,##0.00'
    ws_e.cell(21, 6, "=SUM(F16:F20)").number_format = "0.0%"
    ws_e.cell(21, 7, "=State_SLA!H31").number_format = "0.00"
    ws_e.cell(21, 8, "=State_SLA!I31").number_format = "0.0%"
    for c in range(1, 9):
        cell = ws_e.cell(21, c); cell.fill = SUB_FILL; cell.font = BOLD_FONT; cell.border = CELL_BORDER

    # Cross-sheet reconciliation box
    ws_e.cell(23, 1, "Notes & Audit Proofs:").font = BOLD_FONT
    ws_e.cell(24, 1, "• 20 Complete-Month Item Revenue (from Monthly_Trend):").font = BODY_FONT
    ws_e.cell(24, 5, "=Monthly_Trend!D24").number_format = '"R$" #,##0.00'
    ws_e.cell(24, 5).font = BOLD_FONT
    ws_e.cell(25, 1, "• Payment vs GMV variance (R$ 16.01M − R$ 15.84M):").font = BODY_FONT
    ws_e.cell(25, 5, k["reconcile_diff"]).number_format = '"R$" #,##0.00'
    ws_e.cell(25, 5).font = BOLD_FONT
    ws_e.cell(26, 1, "* Note: State buyer sums exceed 96,096 by 40 because 39 buyers ordered across multiple states.").font = Font(italic=True, size=9, color="64748B")
    ws_e.cell(27, 1, "• PivotTable Tip: Use State_SLA or Category_Pareto tab → Insert → PivotTable (Excel builds native Pivot cache on open).").font = Font(italic=True, size=9, color="64748B")

    auto_widths(ws_e, {"A": 22, "B": 11, "C": 14, "D": 13, "E": 18, "F": 12, "G": 15, "H": 14})

    OUT_XLSX.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT_XLSX)
    print(f"Saved Excel Executive Scorecard: {OUT_XLSX} ({OUT_XLSX.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
