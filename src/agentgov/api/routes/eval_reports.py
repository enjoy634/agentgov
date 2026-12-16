import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import ValidationError

from agentgov.api.auth import AdminPrincipal
from agentgov.evaluation.report import RunReport
from agentgov.schemas import EvalReportListItem

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/eval-reports", tags=["eval"])


def _reports_dir(request: Request) -> Path:
    return Path(request.app.state.settings.reports_root).resolve()


def _read_report(path: Path) -> RunReport | None:
    try:
        return RunReport.model_validate_json(path.read_text(encoding="utf-8"))
    except (OSError, ValidationError):
        logger.warning("skipping unreadable evaluation report: %s", path.name)
        return None


@router.get("", response_model=list[EvalReportListItem], summary="List evaluation reports")
async def list_eval_reports(
    request: Request,
    _admin: AdminPrincipal,
) -> list[EvalReportListItem]:
    reports_dir = _reports_dir(request)
    if not reports_dir.is_dir():
        return []
    items: list[EvalReportListItem] = []
    for path in reports_dir.glob("*.json"):
        report = _read_report(path)
        if report is None:
            continue
        meta = report.metadata
        summary = report.summary
        items.append(
            EvalReportListItem(
                filename=path.name,
                dataset_name=meta.dataset_name,
                dataset_version=meta.dataset_version,
                run_id=meta.run_id,
                model=meta.model,
                backend=meta.backend,
                started_at=meta.started_at,
                passed=summary.passed,
                total_tasks=summary.total_tasks,
                pass_rate=summary.pass_rate,
                cost_usd=summary.cost_usd,
            )
        )
    return sorted(items, key=lambda item: item.started_at, reverse=True)


@router.get("/{filename}", response_model=RunReport, summary="Get one evaluation report")
async def get_eval_report(
    filename: str,
    request: Request,
    _admin: AdminPrincipal,
) -> RunReport:
    if Path(filename).name != filename or not filename.endswith(".json"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Evaluation report not found."
        )
    path = _reports_dir(request) / filename
    if not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Evaluation report not found."
        )
    report = _read_report(path)
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Evaluation report file is invalid.",
        )
    return report
