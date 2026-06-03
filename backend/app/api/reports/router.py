from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from datetime import datetime, timedelta
import pandas as pd
import io

from app.api.deps import get_current_user, require_admin
from app.core.database import get_db
from app.models.models import User, Attendance

router = APIRouter(prefix="/reports", tags=["Reports"])

@router.get("/export/csv", summary="Export Attendance Report as CSV")
async def export_csv(
    start_date: str = Query(..., description="YYYY-MM-DD"),
    end_date: str = Query(..., description="YYYY-MM-DD"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin)
):
    from sqlalchemy import select
    
    start_dt = datetime.strptime(start_date, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)
    
    query = (
        select(Attendance, User)
        .join(User, Attendance.user_id == User.id)
        .where(Attendance.date >= start_dt, Attendance.date < end_dt)
    )
    result = await db.execute(query)
    records = result.all()
    
    data = []
    for att, usr in records:
        data.append({
            "Date": att.date.strftime("%Y-%m-%d"),
            "User Name": usr.full_name,
            "Email": usr.email,
            "Check In": att.check_in_time.strftime("%H:%M:%S") if att.check_in_time else "",
            "Check Out": att.check_out_time.strftime("%H:%M:%S") if att.check_out_time else "",
            "Status": att.status,
            "Duration (mins)": att.duration_minutes
        })
        
    df = pd.DataFrame(data)
    stream = io.StringIO()
    df.to_csv(stream, index=False)
    
    return Response(
        content=stream.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=attendance_report_{start_date}_{end_date}.csv"}
    )
