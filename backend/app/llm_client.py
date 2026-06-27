import json
import re
from typing import Any

import httpx

from backend.app.config import Settings


SYSTEM_PROMPT = """你是一个医药知识图谱问答助手。
当 graph_matched=true 时，只基于提供的知识图谱结果回答，不要编造不存在的药品、检查或诊断结论。
当 graph_matched=false 时，可以使用你的通用医学知识回答，但必须在 summary 或 warnings 中明确标注“知识图谱未命中，以下为模型通用回答”。
必须返回严格 JSON，不要使用 Markdown 代码块。
JSON schema:
{
  "summary": "一句话总结",
  "findings": [{"label": "分类标题", "items": ["条目1", "条目2"]}],
  "warnings": ["安全提醒"],
  "followups": ["建议追问"],
  "display_text": "适合聊天窗口展示的中文答案"
}"""


async def compose_answer(settings: Settings, question: str, graph_result: dict[str, Any], memory: str = "") -> str:
    structured = await compose_structured_answer(settings, question, graph_result, memory)
    return structured["display_text"]


async def compose_structured_answer(
    settings: Settings,
    question: str,
    graph_result: dict[str, Any],
    memory: str = "",
) -> dict[str, Any]:
    fallback = build_fallback_structured_answer(graph_result)
    if not settings.llm_api_key or not settings.llm_base_url:
        return fallback

    url = settings.llm_base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": settings.llm_model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"用户问题：{question}\n\n"
                    f"对话短期记忆：{memory or '无'}\n\n"
                    f"知识图谱检索结果：{graph_result}\n\n"
                    "请严格按 system JSON schema 输出。"
                ),
            },
        ],
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
    }
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"].strip()
            parsed = parse_structured_content(content)
            return normalize_structured_answer(parsed, fallback)
    except Exception:
        return fallback


def build_fallback_answer(graph_result: dict[str, Any]) -> str:
    return build_fallback_structured_answer(graph_result)["display_text"]


def build_fallback_structured_answer(graph_result: dict[str, Any]) -> dict[str, Any]:
    graph_matched = graph_result.get("graph_matched", True)
    findings = [
        {"label": section.get("heading", "结果"), "items": section.get("items", [])[:12]}
        for section in graph_result.get("sections", [])
        if section.get("items")
    ]
    prefix = "知识库结果" if graph_matched else "模型通用回答"
    lines = [f"{prefix}：{graph_result.get('summary', '')}"]
    for finding in findings:
        lines.append(f"{finding['label']}：{'、'.join(finding['items'])}")
    warning = (
        "以上内容来自本地知识图谱，仅用于学习和检索展示，不能替代医生诊断。"
        if graph_matched
        else "知识图谱未命中，以下为模型通用回答，仅供学习参考，不能替代医生诊断。"
    )
    lines.append(f"注意事项：{warning}")
    display_text = "\n".join(line for line in lines if line.strip())
    return {
        "summary": graph_result.get("summary", ""),
        "findings": findings,
        "warnings": [warning],
        "followups": ["查看相关检查", "查看推荐药物", "查看饮食禁忌"],
        "display_text": display_text,
    }


def parse_structured_content(content: str) -> dict[str, Any]:
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", content, flags=re.S)
        if match:
            return json.loads(match.group(0))
    return {"display_text": content}


def normalize_structured_answer(parsed: dict[str, Any], fallback: dict[str, Any]) -> dict[str, Any]:
    summary = str(parsed.get("summary") or fallback["summary"])
    findings = parsed.get("findings")
    if not isinstance(findings, list):
        findings = fallback["findings"]
    normalized_findings = []
    for finding in findings:
        if not isinstance(finding, dict):
            continue
        label = str(finding.get("label") or "结果")
        items = finding.get("items") or []
        if isinstance(items, str):
            items = [items]
        normalized_findings.append({"label": label, "items": [str(item) for item in items if str(item).strip()]})

    warnings = parsed.get("warnings")
    if not isinstance(warnings, list):
        warnings = fallback["warnings"]
    followups = parsed.get("followups")
    if not isinstance(followups, list):
        followups = fallback["followups"]
    display_text = str(parsed.get("display_text") or fallback["display_text"])

    return {
        "summary": summary,
        "findings": normalized_findings,
        "warnings": [str(item) for item in warnings if str(item).strip()],
        "followups": [str(item) for item in followups if str(item).strip()],
        "display_text": display_text,
    }
