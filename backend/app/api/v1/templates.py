"""Public/authenticated template library endpoints (Phase 2)."""

from __future__ import annotations

from fastapi import APIRouter, Query

from app.core.errors import AppError
from app.schemas.automation import GoalKey, TemplateDetail, TemplateSummary
from app.services.template_catalog import get_template, list_templates

router = APIRouter(prefix="/templates", tags=["templates"])


@router.get("", response_model=list[TemplateSummary])
def get_all_templates(
    goal: GoalKey | None = Query(default=None),
    q: str | None = Query(default=None, max_length=120),
) -> list[TemplateSummary]:
    return list_templates(goal=goal, query=q)


@router.get("/{template_key}", response_model=TemplateDetail)
def get_template_detail(template_key: str) -> TemplateDetail:
    template = get_template(template_key)
    if template is None:
        raise AppError(
            status_code=404,
            code="TEMPLATE_NOT_FOUND",
            message="We couldn't find that automation template.",
        )
    return template
