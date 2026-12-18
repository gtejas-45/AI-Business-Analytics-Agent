from io import BytesIO
from pathlib import Path
from textwrap import wrap

import matplotlib.image as mpimg
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
import pandas as pd


def generate_csv_bytes(df: pd.DataFrame) -> bytes:
    # Convert the active DataFrame into downloadable UTF-8 CSV bytes
    buffer = BytesIO()
    df.to_csv(buffer, index=False, encoding="utf-8-sig")
    return buffer.getvalue()


def _safe_str(value, max_len: int = 180) -> str:
    # Shorten long text values so Excel cells stay readable
    text = str(value if value is not None else "")
    return text if len(text) <= max_len else text[: max_len - 3] + "..."


def _style_header_row(ws, row_idx: int = 1):
    # Apply indigo header styling to the specified Excel worksheet row
    fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
    font = Font(bold=True, color="FFFFFF")
    for cell in ws[row_idx]:
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="left", vertical="center")


def _auto_fit_columns(ws, max_width: int = 42):
    # Adjust Excel column widths based on cell content length
    for col in ws.columns:
        col_letter = col[0].column_letter
        longest = 10
        for cell in col:
            val_len = len(str(cell.value or ""))
            if val_len > longest:
                longest = val_len
        ws.column_dimensions[col_letter].width = min(longest + 4, max_width)


def generate_excel_bytes(
    dataset_name: str,
    df: pd.DataFrame,
    profile_report: dict | None = None,
    kpi_report: dict | None = None,
    latest_ai: dict | None = None,
) -> bytes:
    # Create an Excel workbook connecting dataset stats, KPIs, profile, and AI insights
    wb = Workbook()

    # Sheet 1: Executive Summary combining overview, KPIs, and AI recommendations
    ws_summary = wb.active
    ws_summary.title = "Executive Summary"
    ws_summary.append(["InsightForge AI - Automated Business Report", ""])
    ws_summary["A1"].font = Font(bold=True, size=14, color="312E81")
    ws_summary.append(["Dataset Name", dataset_name])
    ws_summary.append(["Total Rows", int(len(df))])
    ws_summary.append(["Total Columns", int(len(df.columns))])

    # Add data quality numbers from the profiling engine if available
    if profile_report:
        dq = profile_report.get("data_quality", {})
        ws_summary.append(["Duplicate Rows", dq.get("duplicate_rows", 0)])
        ws_summary.append(["Missing Cells", dq.get("total_missing_values", 0)])
        ws_summary.append(["Missing %", dq.get("missing_percentage", 0)])

    # Add calculated KPI metrics from the KPI engine if available
    if kpi_report and kpi_report.get("business_kpis"):
        ws_summary.append(["", ""])
        ws_summary.append(["Key Business KPIs", "Value"])
        _style_header_row(ws_summary, ws_summary.max_row)
        for k, v in kpi_report["business_kpis"].items():
            if not isinstance(v, (dict, list)):
                ws_summary.append([k.replace("_", " ").title(), v])

    # Add the latest AI Analyst question and recommendations from AnalysisHistory
    if latest_ai:
        ws_summary.append(["", ""])
        ws_summary.append(["Latest AI Question", latest_ai.get("question", "")])
        ws_summary.append(["Analysis Status", latest_ai.get("status", "")])
        decision = latest_ai.get("decision_support_result") or {}
        recs = decision.get("recommendations") or []
        if recs:
            ws_summary.append(["", ""])
            ws_summary.append(["Priority", "Recommended Action"])
            _style_header_row(ws_summary, ws_summary.max_row)
            for item in recs:
                ws_summary.append([item.get("priority", "Medium"), item.get("action", "")])

    _auto_fit_columns(ws_summary, max_width=65)

    # Sheet 2: Column Profile details from profiling.py
    if profile_report and profile_report.get("column_profiles"):
        ws_prof = wb.create_sheet("Column Profile")
        ws_prof.append(["Column", "Data Type", "Missing Count", "Missing %", "Unique Values"])
        _style_header_row(ws_prof, 1)
        for col_item in profile_report["column_profiles"]:
            ws_prof.append(
                [
                    col_item.get("column_name"),
                    col_item.get("data_type"),
                    col_item.get("missing_count"),
                    col_item.get("missing_percentage"),
                    col_item.get("unique_values"),
                ]
            )
        _auto_fit_columns(ws_prof)

    # Sheet 3: Dataset rows preview (limited to 2,000 rows so Excel opens fast)
    ws_data = wb.create_sheet("Dataset Preview")
    ws_data.append([str(c) for c in df.columns])
    _style_header_row(ws_data, 1)
    preview_df = df.head(2000).where(pd.notna(df.head(2000)), None)
    for row in preview_df.itertuples(index=False, name=None):
        ws_data.append([_safe_str(cell, 500) if isinstance(cell, str) else cell for cell in row])
    _auto_fit_columns(ws_data)

    # Save workbook into memory buffer for FastAPI file response
    output = BytesIO()
    wb.save(output)
    return output.getvalue()


def generate_pdf_bytes(
    dataset_name: str,
    df: pd.DataFrame,
    profile_report: dict | None = None,
    kpi_report: dict | None = None,
    latest_ai: dict | None = None,
    chart_paths: list[str] | None = None,
) -> bytes:
    # Build a multi-page PDF report using matplotlib PdfPages (no external PDF tools needed)
    buffer = BytesIO()

    with PdfPages(buffer) as pdf:
        # Page 1: Dataset overview, KPIs, and numerical summary
        fig = Figure(figsize=(8.5, 11))
        ax = fig.add_axes([0.07, 0.06, 0.86, 0.88])
        ax.axis("off")

        y = 0.96
        ax.text(0.0, y, "InsightForge AI - Executive Business Report", fontsize=18, fontweight="bold", color="#312E81")
        y -= 0.035
        ax.text(0.0, y, f"Dataset: {dataset_name}", fontsize=11, color="#475569")
        y -= 0.025
        ax.plot([0, 1], [y, y], color="#CBD5E1", linewidth=1)
        y -= 0.04

        # Section 1: Data quality metrics
        ax.text(0.0, y, "1. Dataset Overview & Data Quality", fontsize=13, fontweight="bold", color="#1E293B")
        y -= 0.03
        dq = (profile_report or {}).get("data_quality", {})
        overview_lines = [
            f"• Total Rows: {len(df):,}   |   Total Columns: {len(df.columns)}",
            f"• Missing Values: {dq.get('total_missing_values', int(df.isna().sum().sum())):,} "
            f"({dq.get('missing_percentage', 0)}%)",
            f"• Duplicate Rows: {dq.get('duplicate_rows', int(df.duplicated().sum())):,}",
        ]
        for line in overview_lines:
            ax.text(0.02, y, line, fontsize=10, color="#334155")
            y -= 0.028

        # Section 2: KPIs fetched from the latest KPI run
        y -= 0.02
        ax.text(0.0, y, "2. Key Performance Indicators (KPIs)", fontsize=13, fontweight="bold", color="#1E293B")
        y -= 0.03

        business_kpis = (kpi_report or {}).get("business_kpis", {})
        formatted_kpis = (kpi_report or {}).get("formatted_kpis", [])
        general_kpis = (kpi_report or {}).get("general_kpis", {})
        num_metrics = general_kpis.get("numerical_metrics", general_kpis) if isinstance(general_kpis, dict) else {}

        kpi_rows = []
        if formatted_kpis:
            for item in formatted_kpis[:10]:
                kpi_rows.append((item.get("label", item.get("key", "")), str(item.get("formatted_value", ""))))
        else:
            for k, v in business_kpis.items():
                if not isinstance(v, (dict, list)):
                    kpi_rows.append((k.replace("_", " ").title(), f"{v:,.2f}" if isinstance(v, (int, float)) else str(v)))

        if not kpi_rows and num_metrics:
            for col_name, stats in list(num_metrics.items())[:6]:
                if isinstance(stats, dict) and "sum" in stats:
                    kpi_rows.append((f"{col_name} (Total / Avg)", f"{stats.get('sum', 0):,.2f} / {stats.get('mean', 0):,.2f}"))

        if kpi_rows:
            for label, val in kpi_rows[:10]:
                ax.text(0.02, y, f"• {label}:", fontsize=10, fontweight="bold", color="#334155")
                ax.text(0.45, y, val, fontsize=10, color="#4F46E5")
                y -= 0.026
        else:
            ax.text(0.02, y, "• No KPI report generated yet. Run KPI Dashboard for business metrics.", fontsize=10, color="#64748B")
            y -= 0.028

        # Section 3: Summary statistics for numeric columns
        y -= 0.025
        ax.text(0.0, y, "3. Numerical Columns Summary", fontsize=13, fontweight="bold", color="#1E293B")
        y -= 0.03
        num_cols = df.select_dtypes(include="number").columns.tolist()[:7]
        if num_cols:
            ax.text(0.02, y, f"{'Column':<24} {'Mean':>12} {'Min':>12} {'Max':>12}", fontsize=9, fontweight="bold", family="monospace", color="#475569")
            y -= 0.022
            for col in num_cols:
                s = pd.to_numeric(df[col], errors="coerce").dropna()
                if s.empty:
                    continue
                row_str = f"{str(col)[:22]:<24} {s.mean():>12,.2f} {s.min():>12,.2f} {s.max():>12,.2f}"
                ax.text(0.02, y, row_str, fontsize=9, family="monospace", color="#334155")
                y -= 0.022
        else:
            ax.text(0.02, y, "• No numeric columns detected.", fontsize=10, color="#64748B")

        pdf.savefig(fig)

        # Page 2: AI Analyst recommendations, risks, and root cause findings if available
        if latest_ai:
            fig2 = Figure(figsize=(8.5, 11))
            ax2 = fig2.add_axes([0.07, 0.06, 0.86, 0.88])
            ax2.axis("off")

            y = 0.96
            ax2.text(0.0, y, "AI Analyst Insights & Recommendations", fontsize=16, fontweight="bold", color="#312E81")
            y -= 0.035

            q_lines = wrap(f"Question: {latest_ai.get('question', '')}", width=85)
            for ql in q_lines[:3]:
                ax2.text(0.0, y, ql, fontsize=10, fontweight="bold", color="#334155")
                y -= 0.024

            y -= 0.02
            decision = latest_ai.get("decision_support_result") or {}
            recs = decision.get("recommendations") or []
            risks = decision.get("risks") or []

            ax2.text(0.0, y, "Recommended Business Actions", fontsize=12, fontweight="bold", color="#1E293B")
            y -= 0.028
            if recs:
                for item in recs[:6]:
                    action_lines = wrap(f"[{item.get('priority', 'Medium')}] {item.get('action', '')}", width=85)
                    for line in action_lines:
                        if y < 0.12:
                            break
                        ax2.text(0.02, y, line, fontsize=9.5, color="#334155")
                        y -= 0.022
                    y -= 0.006
            else:
                ax2.text(0.02, y, "• No structured recommendations recorded.", fontsize=9.5, color="#64748B")
                y -= 0.026

            y -= 0.02
            ax2.text(0.0, y, "Identified Business Risks", fontsize=12, fontweight="bold", color="#1E293B")
            y -= 0.028
            if risks:
                for item in risks[:5]:
                    risk_lines = wrap(f"• {item.get('risk', '')}", width=85)
                    for line in risk_lines:
                        if y < 0.10:
                            break
                        ax2.text(0.02, y, line, fontsize=9.5, color="#991B1B")
                        y -= 0.022
                    y -= 0.006
            else:
                ax2.text(0.02, y, "• No critical risks flagged.", fontsize=9.5, color="#64748B")
                y -= 0.026

            root = latest_ai.get("root_cause_result") or {}
            obs = root.get("observations") or []
            if obs and y > 0.22:
                y -= 0.02
                ax2.text(0.0, y, "Root Cause Observations", fontsize=12, fontweight="bold", color="#1E293B")
                y -= 0.028
                for ob in obs[:5]:
                    for line in wrap(f"• {ob}", width=85):
                        if y < 0.08:
                            break
                        ax2.text(0.02, y, line, fontsize=9.5, color="#334155")
                        y -= 0.022

            pdf.savefig(fig2)

        # Page 3+: Embed up to 4 generated EDA charts (2 charts per page)
        valid_charts = [
            Path(p) for p in (chart_paths or [])
            if p and Path(p).is_file()
        ][:4]

        for idx in range(0, len(valid_charts), 2):
            fig_c = Figure(figsize=(8.5, 11))
            fig_c.suptitle("Key Visual Insights", fontsize=14, fontweight="bold", color="#312E81", y=0.96)

            pair = valid_charts[idx : idx + 2]
            for pos, img_path in enumerate(pair):
                ax_img = fig_c.add_subplot(2, 1, pos + 1)
                img = mpimg.imread(str(img_path))
                ax_img.imshow(img)
                ax_img.set_title(img_path.stem.replace("_", " ").title(), fontsize=11, color="#1E293B")
                ax_img.axis("off")

            pdf.savefig(fig_c)

    return buffer.getvalue()
