"""Study Copilot FastAPI application."""

import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, File, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from app.config import Settings
from app.services import AppError, Service

settings = Settings()
service = Service(settings)
app = FastAPI(title="Study Copilot", version=settings.APP_VERSION)
app.state.service = service
app.mount("/static", StaticFiles(directory=Path(__file__).resolve().parent / "static"), name="static")

COOKIE_NAME = "study_copilot_ws"
MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; "
        "style-src 'self' https://fonts.googleapis.com; "
        "font-src https://fonts.gstatic.com; img-src 'self' data:; "
        "connect-src 'self'; object-src 'none'; base-uri 'self'; "
        "form-action 'self'; frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}
DOCS_PATHS = {"/docs", "/redoc"}
DOCS_CSP = (
    "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "img-src 'self' data: https://fastapi.tiangolo.com; "
    "font-src 'self' https://fonts.gstatic.com; connect-src 'self'; "
    "frame-ancestors 'none'"
)


def get_service(request: Request) -> Service:
    return request.app.state.service


def _current_settings(request: Request):
    svc = getattr(request.app.state, "service", None)
    return getattr(svc, "settings", settings)


def _normalize_origin(value: str) -> str:
    raw = value.strip().rstrip("/")
    if not raw:
        return ""
    parsed = urlsplit(raw)
    if not parsed.scheme or not parsed.netloc:
        return raw.lower()
    return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}"


def _origin_allowed(request: Request, current_settings) -> bool:
    """Allow same-origin and configured origins; reject cross-site browser POSTs."""
    origin = request.headers.get("origin")
    if origin is None:
        # Non-browser clients (curl, server-to-server) do not send Origin.
        return True
    normalized = _normalize_origin(origin)
    if not normalized or normalized == "null":
        return False
    allowed_extra = {
        _normalize_origin(item)
        for item in current_settings.ALLOWED_ORIGINS.split(",")
        if item.strip()
    }
    if normalized in allowed_extra:
        return True
    host = request.headers.get("host", "")
    scheme = request.url.scheme
    if current_settings.TRUST_PROXY:
        forwarded_host = request.headers.get("x-forwarded-host", "")
        if forwarded_host:
            host = forwarded_host.split(",")[0].strip()
        forwarded_proto = request.headers.get("x-forwarded-proto", "")
        if forwarded_proto:
            scheme = forwarded_proto.split(",")[0].strip()
    expected = {
        _normalize_origin(f"{scheme}://{host}"),
        _normalize_origin(f"{request.url.scheme}://{request.url.netloc}"),
    }
    expected.discard("")
    return normalized in expected


def get_client_ip(request: Request) -> str:
    if _current_settings(request).TRUST_PROXY:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def workspace(request: Request, svc: Service = Depends(get_service)) -> tuple[int, str, bool]:
    token = request.cookies.get(COOKIE_NAME)
    return svc.get_or_create_workspace(token)


def wants_async(request: Request) -> bool:
    return request.query_params.get("async", "").lower() in ("1", "true", "yes")


async def _json_body(request: Request) -> dict[str, Any]:
    """Parse a JSON object body, mapping malformed input to a 400 AppError."""
    try:
        body = await request.json()
    except Exception as e:
        raise AppError(400, "BAD_JSON", "Request body must be valid JSON.") from e
    if not isinstance(body, dict):
        raise AppError(400, "BAD_JSON", "Request body must be a JSON object.")
    return body


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    headers = {"Retry-After": str(exc.retry_after)} if exc.retry_after is not None else None
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message}},
        headers=headers,
    )


def _cookie_secure(request: Request) -> bool:
    if _current_settings(request).COOKIE_SECURE:
        return True
    forwarded = request.headers.get("x-forwarded-proto", "")
    if forwarded and forwarded.split(",")[0].strip().lower() == "https":
        return True
    return request.url.scheme == "https"


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    current_settings = _current_settings(request)
    if (
        request.method.upper() in MUTATING_METHODS
        and not _origin_allowed(request, current_settings)
    ):
        response = JSONResponse(
            status_code=403,
            content={
                "error": {
                    "code": "BAD_ORIGIN",
                    "message": "Cross-origin request rejected.",
                }
            },
        )
    else:
        response = await call_next(request)
    for name, value in SECURITY_HEADERS.items():
        if name == "Content-Security-Policy" and request.url.path in DOCS_PATHS:
            value = DOCS_CSP
        response.headers.setdefault(name, value)
    return response


@app.middleware("http")
async def attach_workspace_cookie(request: Request, call_next):
    response = await call_next(request)
    # Always replace the cookie when the request minted a new workspace. This
    # includes the case where the browser sent a stale token (for example after
    # the free-tier server restarted and SQLite was wiped): the old token is no
    # longer valid, so keeping it would strand every following request in a
    # fresh empty workspace and make created courses/uploads disappear.
    token = getattr(request.state, "new_workspace_token", None)
    if token:
        response.set_cookie(
            COOKIE_NAME,
            token,
            httponly=True,
            samesite="lax",
            secure=_cookie_secure(request),
            max_age=60 * 60 * 24 * 365,
        )
    return response


def _public_build_id(raw: str) -> str:
    """Return a non-sensitive build identifier, never arbitrary environment text."""
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "", str(raw or ""))[:64]
    return cleaned or "unknown"


@app.get("/health")
@app.get("/healthz")
def health(request: Request) -> dict[str, str]:
    current_settings = _current_settings(request)
    return {
        "status": "ok",
        "version": current_settings.APP_VERSION,
        "build": _public_build_id(current_settings.BUILD_COMMIT),
    }


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    html = (Path(__file__).resolve().parent / "templates" / "index.html").read_text(encoding="utf-8")
    return HTMLResponse(content=html)


@app.get("/api/state")
def api_state(request: Request, svc: Service = Depends(get_service)) -> dict[str, Any]:
    ws_id, token, is_new = workspace(request, svc)
    if is_new:
        request.state.new_workspace_token = token
    return svc.state(ws_id)


@app.post("/api/ask")
async def api_ask(request: Request, svc: Service = Depends(get_service)) -> dict[str, Any]:
    ws_id, token, is_new = workspace(request, svc)
    if is_new:
        request.state.new_workspace_token = token
    current_settings = _current_settings(request)
    body = await _json_body(request)
    question = str(body.get("question", "")).strip()
    if not question or len(question) > current_settings.MAX_QUESTION_CHARS:
        raise AppError(
            400,
            "BAD_QUESTION",
            f"Question is required and must be under {current_settings.MAX_QUESTION_CHARS} characters.",
        )
    svc.check_run_rate(ws_id, get_client_ip(request))
    return svc.ask(ws_id, question, async_mode=wants_async(request))


@app.post("/api/quiz")
async def api_quiz(request: Request, svc: Service = Depends(get_service)) -> dict[str, Any]:
    ws_id, token, is_new = workspace(request, svc)
    if is_new:
        request.state.new_workspace_token = token
    body = await _json_body(request)
    svc.check_run_rate(ws_id, get_client_ip(request))
    return svc.quiz(
        ws_id, body.get("count"), bool(body.get("focus_weak", False)),
        async_mode=wants_async(request),
    )


@app.post("/api/grade")
async def api_grade(request: Request, svc: Service = Depends(get_service)) -> dict[str, Any]:
    ws_id, token, is_new = workspace(request, svc)
    if is_new:
        request.state.new_workspace_token = token
    current_settings = _current_settings(request)
    body = await _json_body(request)
    raw_qid = body.get("question_id")
    if raw_qid is None:
        raise AppError(400, "BAD_REQUEST", "question_id is required.")
    try:
        question_id = int(raw_qid)
    except (TypeError, ValueError) as e:
        raise AppError(400, "BAD_REQUEST", "question_id must be an integer.") from e
    answer = str(body.get("answer", "")).strip()
    if not answer or len(answer) > current_settings.MAX_ANSWER_CHARS:
        raise AppError(
            400,
            "BAD_ANSWER",
            f"Answer is required and must be under {current_settings.MAX_ANSWER_CHARS} characters.",
        )
    raw_key = body.get("submission_id") or request.headers.get("idempotency-key")
    submission_id = None
    if raw_key is not None:
        submission_id = str(raw_key).strip()
        if not submission_id or len(submission_id) > 128:
            raise AppError(
                400, "BAD_REQUEST", "submission_id must be between 1 and 128 characters."
            )
    svc.check_run_rate(ws_id, get_client_ip(request))
    return svc.grade(
        ws_id, question_id, answer,
        async_mode=wants_async(request), idempotency_key=submission_id,
    )


@app.post("/api/plan")
async def api_plan(request: Request, svc: Service = Depends(get_service)) -> dict[str, Any]:
    ws_id, token, is_new = workspace(request, svc)
    if is_new:
        request.state.new_workspace_token = token
    body = await _json_body(request)
    svc.check_run_rate(ws_id, get_client_ip(request))
    return svc.plan(ws_id, body.get("exam_date"), async_mode=wants_async(request))


@app.post("/api/probe")
def api_probe(request: Request, svc: Service = Depends(get_service)) -> dict[str, Any]:
    ws_id, token, is_new = workspace(request, svc)
    if is_new:
        request.state.new_workspace_token = token
    svc.check_run_rate(ws_id, get_client_ip(request))
    return svc.probe(ws_id, async_mode=wants_async(request))


@app.get("/api/runs/latest")
def api_latest_run(
    request: Request, svc: Service = Depends(get_service)
) -> dict[str, Any]:
    ws_id = svc.lookup_workspace(request.cookies.get(COOKIE_NAME))
    if ws_id is None:
        return {"run": None}
    return {"run": svc.latest_run(ws_id)}


@app.get("/api/runs/{run_id}")
def api_run(run_id: str, request: Request, svc: Service = Depends(get_service)) -> dict[str, Any]:
    ws_id = svc.lookup_workspace(request.cookies.get(COOKIE_NAME))
    if ws_id is None:
        raise AppError(404, "NOT_FOUND", "Run not found.")
    return svc.get_run(ws_id, run_id)


@app.get("/api/sources/{doc_id}/pages/{page}")
def api_source_page(
    doc_id: str, page: int, request: Request, svc: Service = Depends(get_service)
) -> dict[str, Any]:
    ws_id = svc.lookup_workspace(request.cookies.get(COOKIE_NAME))
    if ws_id is None:
        raise AppError(404, "NOT_FOUND", "Source page not found.")
    return svc.page_text(ws_id, doc_id, page)


@app.get("/api/export/study-guide.pdf")
def api_export_study_guide(
    request: Request, svc: Service = Depends(get_service)
) -> Response:
    ws_id = svc.lookup_workspace(request.cookies.get(COOKIE_NAME))
    if ws_id is None:
        raise AppError(404, "NOT_FOUND", "Open the study desk before exporting a study guide.")
    filename, pdf = svc.study_guide_pdf(ws_id)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/upload")
async def api_upload(
    request: Request,
    file: UploadFile = File(...),
    svc: Service = Depends(get_service),
) -> dict[str, Any]:
    ws_id, token, is_new = workspace(request, svc)
    if is_new:
        request.state.new_workspace_token = token
    svc.check_upload_rate(get_client_ip(request))
    data = await file.read(_current_settings(request).MAX_UPLOAD_BYTES + 1)
    return svc.upload(ws_id, file.filename or "upload.pdf", data)


@app.get("/api/courses")
def api_list_courses(
    request: Request, svc: Service = Depends(get_service)
) -> dict[str, Any]:
    ws_id, token, is_new = workspace(request, svc)
    if is_new:
        request.state.new_workspace_token = token
    active = svc.default_course(ws_id)
    return {"courses": svc.list_courses(ws_id), "active_course_id": active}


@app.post("/api/courses/demo")
def api_demo_course(request: Request, svc: Service = Depends(get_service)) -> dict[str, Any]:
    ws_id, token, is_new = workspace(request, svc)
    if is_new:
        request.state.new_workspace_token = token
    course_id = svc.activate_demo(ws_id)
    return {"course_id": course_id, "is_demo": True}


@app.post("/api/courses")
async def api_courses(request: Request, svc: Service = Depends(get_service)) -> dict[str, Any]:
    ws_id, token, is_new = workspace(request, svc)
    if is_new:
        request.state.new_workspace_token = token
    body = await _json_body(request)
    title = str(body.get("title", "")).strip()
    if not title:
        raise AppError(400, "BAD_TITLE", "Course title is required.")
    course_id = svc.create_course(ws_id, title, body.get("exam_date"))
    return {"course_id": course_id, "title": title, "exam_date": body.get("exam_date")}


@app.post("/api/courses/select")
async def api_select_course(
    request: Request, svc: Service = Depends(get_service)
) -> dict[str, Any]:
    ws_id, token, is_new = workspace(request, svc)
    if is_new:
        request.state.new_workspace_token = token
    body = await _json_body(request)
    raw_id = body.get("course_id")
    if raw_id is None:
        raise AppError(400, "BAD_REQUEST", "course_id is required.")
    try:
        course_id = int(raw_id)
    except (TypeError, ValueError) as e:
        raise AppError(400, "BAD_REQUEST", "course_id must be an integer.") from e
    return svc.set_active_course(ws_id, course_id)


@app.post("/api/reset")
def api_reset(request: Request, svc: Service = Depends(get_service)) -> dict[str, Any]:
    ws_id, token, is_new = workspace(request, svc)
    if is_new:
        request.state.new_workspace_token = token
    svc.reset_workspace(ws_id)
    return {"reset": True, "course_id": None}
