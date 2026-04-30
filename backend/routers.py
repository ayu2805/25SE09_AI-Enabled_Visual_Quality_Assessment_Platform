import threading
import hashlib
from typing import List
from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile, File, Form
from fastapi.responses import Response

from database import db_connection
from schemas import (
    MaestroFlowRequest, MaestroFlowUpdateRequest, MonitorRequest,
    CompareRequest, SaveLabelsRequest
)
from services import (
    extract_app_id, monitor_task, compare_task, ACTIVE_SESSIONS
)

router = APIRouter()

@router.post("/flows")
def create_flow(req: MaestroFlowRequest):
    if not extract_app_id(req.content):
        raise HTTPException(status_code=400, detail="YAML must contain an 'appId' line (e.g. appId: com.example.app)")
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO maestro_flows (name, content) VALUES (%s, %s)",
            (req.name.strip(), req.content)
        )
        flow_id = cur.lastrowid
        cur.execute("SELECT id, created_at FROM maestro_flows WHERE id = %s", (flow_id,))
        row = cur.fetchone()
        conn.commit()
        cur.close()
    return {"id": row[0], "name": req.name.strip(), "created_at": row[1]}

@router.get("/flows")
def get_flows():
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, name, content, created_at FROM maestro_flows ORDER BY created_at DESC")
        rows = cur.fetchall()
        cur.close()
    return [
        {"id": r[0], "name": r[1], "content": r[2], "date": r[3]}
        for r in rows
    ]

@router.get("/flows/{flow_id}")
def get_flow(flow_id: int):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, name, content, created_at FROM maestro_flows WHERE id = %s", (flow_id,))
        row = cur.fetchone()
        cur.close()
    if not row:
        raise HTTPException(status_code=404, detail="Flow not found")
    return {"id": row[0], "name": row[1], "content": row[2], "date": row[3]}

@router.put("/flows/{flow_id}")
def update_flow(flow_id: int, req: MaestroFlowUpdateRequest):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT content FROM maestro_flows WHERE id = %s", (flow_id,))
        existing = cur.fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Flow not found")

        new_content = req.content if req.content is not None else existing[0]
        if not extract_app_id(new_content):
            raise HTTPException(status_code=400, detail="YAML must contain an 'appId' line (e.g. appId: com.example.app)")

        updates = []
        params = []
        if req.name is not None:
            updates.append("name = %s")
            params.append(req.name.strip())
        if req.content is not None:
            updates.append("content = %s")
            params.append(req.content)

        if not updates:
            raise HTTPException(status_code=400, detail="No fields to update")

        params.append(flow_id)
        cur.execute(f"UPDATE maestro_flows SET {', '.join(updates)} WHERE id = %s", params)
        conn.commit()
        cur.close()
    return {"status": "updated", "id": flow_id}

@router.delete("/flows/{flow_id}")
def delete_flow(flow_id: int):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM maestro_flows WHERE id = %s", (flow_id,))
        row = cur.fetchone()
        if row:
            cur.execute("DELETE FROM maestro_flows WHERE id = %s", (flow_id,))
        conn.commit()
        cur.close()
    if not row:
        raise HTTPException(status_code=404, detail="Flow not found")
    return {"status": "deleted", "id": flow_id}

@router.post("/monitor/start")
def start_monitor(req: MonitorRequest, background_tasks: BackgroundTasks):
    if "monitoring" in ACTIVE_SESSIONS:
        raise HTTPException(status_code=400, detail="Monitoring already in progress")

    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT content FROM maestro_flows WHERE id = %s", (req.flow_id,))
        row = cur.fetchone()
        cur.close()
    if not row:
        raise HTTPException(status_code=404, detail="Flow not found")
    package = extract_app_id(row[0])
    if not package:
        raise HTTPException(status_code=400, detail="Flow YAML has no valid appId")

    stop_event = threading.Event()
    ACTIVE_SESSIONS["monitoring"] = stop_event
    background_tasks.add_task(monitor_task, req.flow_id, stop_event)
    return {"status": "monitoring_started", "package": package}

@router.post("/monitor/stop")
def stop_monitor():
    if "monitoring" in ACTIVE_SESSIONS:
        ACTIVE_SESSIONS["monitoring"].set()
    return {"status": "monitoring_stopped"}

@router.get("/monitor/status")
def get_monitor_status():
    return {"active": "monitoring" in ACTIVE_SESSIONS}

@router.post("/compare")
def start_comparison(req: CompareRequest, background_tasks: BackgroundTasks):
    background_tasks.add_task(compare_task, req.package, req.v1, req.v2, req.ignore_top)
    return {"status": "comparison_queued"}

@router.get("/reports")
def get_reports():
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, package, v1, v2, created_at FROM comparison_reports ORDER BY created_at DESC")
        rows = cur.fetchall()
        cur.close()
    return [{"id": r[0], "package": r[1], "v1": r[2], "v2": r[3], "date": r[4]} for r in rows]

@router.get("/reports/{report_id}")
def get_report_detail(report_id: int):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT report_text FROM comparison_reports WHERE id = %s", (report_id,))
        row = cur.fetchone()

        if not row:
            raise HTTPException(status_code=404, detail="Report not found")

        cur.execute("SELECT id, image_name FROM comparison_artifacts WHERE report_id = %s", (report_id,))
        artifacts = [{"id": r[0], "name": r[1], "url": f"/artifacts/{r[0]}"} for r in cur.fetchall()]

        cur.close()
    return {"report": row[0], "artifacts": artifacts}

@router.delete("/reports/{report_id}")
def delete_report(report_id: int):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM comparison_reports WHERE id = %s", (report_id,))
        row = cur.fetchone()
        if row:
            cur.execute("DELETE FROM comparison_artifacts WHERE report_id = %s", (report_id,))
            cur.execute("DELETE FROM comparison_reports WHERE id = %s", (report_id,))
        conn.commit()
        cur.close()
    if not row:
        raise HTTPException(status_code=404, detail="Report not found")
    return {"status": "deleted", "id": report_id}

@router.get("/reports/{report_id}/labels")
def get_report_labels(report_id: int):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT screen_number, change_number, change_text, label "
            "FROM change_labels WHERE report_id = %s ORDER BY screen_number, change_number",
            (report_id,)
        )
        rows = cur.fetchall()
        cur.close()
    return [
        {"screen_number": r[0], "change_number": r[1], "change_text": r[2], "label": r[3]}
        for r in rows
    ]

@router.put("/reports/{report_id}/labels")
def save_report_labels(report_id: int, req: SaveLabelsRequest):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM comparison_reports WHERE id = %s", (report_id,))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Report not found")

        for lbl in req.labels:
            cur.execute(
                """
                INSERT INTO change_labels (report_id, screen_number, change_number, change_text, label)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE label = VALUES(label), change_text = VALUES(change_text)
                """,
                (report_id, lbl.screen_number, lbl.change_number, lbl.change_text, lbl.label),
            )
        conn.commit()
        cur.close()
    return {"status": "saved", "count": len(req.labels)}

@router.get("/artifacts/{artifact_id}")
def get_artifact(artifact_id: int):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT image_data FROM comparison_artifacts WHERE id = %s", (artifact_id,))
        row = cur.fetchone()
        cur.close()
    if not row:
        raise HTTPException(status_code=404, detail="Image not found")
    return Response(content=row[0], media_type="image/jpeg")

@router.get("/screenshots")
def get_screenshots():
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, package, version, image_hash, created_at FROM screenshots ORDER BY created_at DESC"
        )
        rows = cur.fetchall()
        cur.close()
    return [
        {"id": r[0], "package": r[1], "version": r[2], "image_hash": r[3], "date": r[4]}
        for r in rows
    ]

@router.post("/screenshots")
async def upload_screenshots(
    package: str = Form(...),
    version: str = Form(...),
    files: List[UploadFile] = File(...)
):
    with db_connection() as conn:
        cur = conn.cursor()
        for file in files:
            content = await file.read()
            img_hash = hashlib.md5(content).hexdigest()
            cur.execute(
                "INSERT INTO screenshots (package, version, image_hash, image_data) VALUES (%s, %s, %s, %s)",
                (package, version, img_hash, content)
            )
        conn.commit()
        cur.close()
    return {"status": "uploaded", "count": len(files)}

@router.delete("/screenshots/{screenshot_id}")
def delete_screenshot(screenshot_id: int):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM screenshots WHERE id = %s", (screenshot_id,))
        row = cur.fetchone()
        if row:
            cur.execute("DELETE FROM screenshots WHERE id = %s", (screenshot_id,))
        conn.commit()
        cur.close()
    if not row:
        raise HTTPException(status_code=404, detail="Screenshot not found")
    return {"status": "deleted", "id": screenshot_id}

@router.delete("/screenshots")
def delete_screenshots_bulk(package: str = None, version: str = None):
    with db_connection() as conn:
        cur = conn.cursor()
        conditions = []
        params = []
        if package:
            conditions.append("package = %s")
            params.append(package)
        if version:
            conditions.append("version = %s")
            params.append(version)

        where_clause = (" WHERE " + " AND ".join(conditions)) if conditions else ""
        cur.execute(f"SELECT id FROM screenshots{where_clause}", params)
        deleted = cur.fetchall()
        if deleted:
            cur.execute(f"DELETE FROM screenshots{where_clause}", params)
        conn.commit()
        cur.close()
    return {"status": "deleted", "count": len(deleted)}

@router.get("/available-data")
def get_available_data():
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT package, version FROM screenshots ORDER BY version")
        rows = cur.fetchall()
        cur.close()
    if not rows:
        return []
    return [{"package": r[0], "version": r[1]} for r in rows]

@router.get("/screenshots/{screenshot_id}")
def get_screenshot_image(screenshot_id: int):
    with db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT image_data FROM screenshots WHERE id=%s", (screenshot_id,))
        row = cur.fetchone()
        cur.close()
    if not row:
        raise HTTPException(status_code=404, detail="Screenshot not found")
    return Response(content=bytes(row[0]), media_type="image/png")