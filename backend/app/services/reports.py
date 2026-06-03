"""
Report generation service — CSV, Excel, and PDF export.
"""
from __future__ import annotations

import csv
import io
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.core.config import settings
from app.core.logger import get_logger
from app.models.models import Attendance, User

logger = get_logger(__name__)
REPORTS_DIR = Path(settings.REPORTS_DIR)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


async def _query_attendance(
    db: AsyncSession,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    department_code: Optional[str] = None,
    user_id: Optional[uuid.UUID] = None,
    status: Optional[str] = None,
) -> Sequence[Attendance]:
    """Common query builder for report data."""
    q = (
        select(Attendance)
        .options(joinedload(Attendance.user).joinedload(User.department))
        .order_by(Attendance.date.desc())
    )
    if start_date:
        q = q.where(Attendance.date >= datetime(start_date.year, start_date.month, start_date.day, tzinfo=timezone.utc))
    if end_date:
        from datetime import timedelta
        end_dt = datetime(end_date.year, end_date.month, end_date.day, tzinfo=timezone.utc) + timedelta(days=1)
        q = q.where(Attendance.date < end_dt)
    if user_id:
        q = q.where(Attendance.user_id == user_id)
    if status:
        q = q.where(Attendance.status == status)
    if department_code:
        from app.models.models import Department
        q = q.join(User, Attendance.user_id == User.id).join(User.department).where(
            Department.code == department_code
        )

    result = await db.execute(q)
    return result.unique().scalars().all()


def _attendance_to_rows(records: Sequence[Attendance]) -> list[dict]:
    rows = []
    for r in records:
        rows.append({
            "Date": str(r.date.date()) if r.date else "",
            "User": r.user.full_name if r.user else "",
            "Email": r.user.email if r.user else "",
            "Roll Number": r.user.roll_number if r.user else "",
            "Department": r.user.department.code if r.user and r.user.department else "",
            "Check In": str(r.check_in_time) if r.check_in_time else "",
            "Check Out": str(r.check_out_time) if r.check_out_time else "",
            "Status": r.status,
            "Late": "Yes" if r.is_late else "No",
            "Duration (min)": r.duration_minutes or "",
            "Confidence": r.recognition_confidence or "",
        })
    return rows


class ReportService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_attendance_data(self, **filters) -> list[dict]:
        records = await _query_attendance(self.db, **filters)
        return _attendance_to_rows(records)

    async def generate_csv(self, **filters) -> bytes:
        rows = await self.get_attendance_data(**filters)
        if not rows:
            return b"No data found"

        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
        return output.getvalue().encode("utf-8")

    async def generate_excel(self, **filters) -> bytes:
        """Generate an Excel file using openpyxl."""
        import openpyxl
        rows = await self.get_attendance_data(**filters)
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Attendance Report"

        if rows:
            headers = list(rows[0].keys())
            ws.append(headers)
            for row in rows:
                ws.append([str(row[h]) for h in headers])

        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()

    async def generate_pdf(self, **filters) -> bytes:
        """Generate a simple PDF using reportlab."""
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
        from reportlab.lib.styles import getSampleStyleSheet

        rows = await self.get_attendance_data(**filters)
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=landscape(A4))
        elements = []

        styles = getSampleStyleSheet()
        elements.append(Paragraph("Attendance Report", styles["Title"]))

        if rows:
            headers = list(rows[0].keys())
            table_data = [headers]
            for row in rows:
                table_data.append([str(row[h])[:20] for h in headers])

            t = Table(table_data, repeatRows=1)
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2d3748")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fafc")]),
            ]))
            elements.append(t)
        else:
            elements.append(Paragraph("No attendance records found.", styles["Normal"]))

        doc.build(elements)
        return buf.getvalue()
