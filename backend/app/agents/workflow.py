import asyncio
import logging
import re
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from app.agents.visual_critic import inspect_html_layout
from app.services.html_sanitizer import render_prompt_template, sanitize_generated_html
from app.services.llm.router import LLMRouter
from app.services.prompt_loader import PromptLoader

logger = logging.getLogger(__name__)


class DocumentState(TypedDict):
    user_prompt: str
    files: list[dict[str, Any]]
    json_outline: str
    html: str
    critique_issues: list[str]
    iteration: int
    max_iterations: int


def extract_json_block(raw: str) -> str:
    cleaned = raw.strip()
    match = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    brace_match = re.search(r"(\{.*\}|\[.*\])", cleaned, re.DOTALL)
    return brace_match.group(1).strip() if brace_match else cleaned


def extract_html_block(raw: str) -> str:
    cleaned = raw.strip()
    match = re.search(r"```(?:html)?\s*(.*?)\s*```", cleaned, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    tag_match = re.search(r"(<.*>)", cleaned, re.DOTALL)
    return tag_match.group(1).strip() if tag_match else cleaned


def build_document_workflow(
    prompt_loader: PromptLoader,
    llm: LLMRouter,
):
    """Build the closed-loop LangGraph workflow: Plan -> Render -> Visual Critic -> Refine."""

    async def plan_content(state: DocumentState) -> dict[str, Any]:
        template = prompt_loader.load("content_planner")
        planner_prompt = render_prompt_template(
            template,
            {"prompt": f"<user_prompt>\n{state['user_prompt']}\n</user_prompt>"},
        )
        payload: list[Any] = [planner_prompt, *state["files"]]
        raw_json = await asyncio.to_thread(llm.generate, payload)
        return {"json_outline": extract_json_block(raw_json)}

    async def render_html(state: DocumentState) -> dict[str, Any]:
        template = prompt_loader.load("startup_pitch")
        renderer_prompt = render_prompt_template(
            template,
            {
                "json_outline": state["json_outline"],
                "user_prompt": f"<user_prompt>\n{state['user_prompt']}\n</user_prompt>",
            },
        )
        payload: list[Any] = [renderer_prompt, *state["files"]]
        raw_html = await asyncio.to_thread(llm.generate, payload)
        sanitized = sanitize_generated_html(extract_html_block(raw_html))
        return {"html": sanitized}

    async def visual_critic(state: DocumentState) -> dict[str, Any]:
        issues = await inspect_html_layout(state["html"])
        if issues:
            logger.info("Visual critic detected %d issue(s): %s", len(issues), issues)
        return {"critique_issues": issues}

    async def refine_html(state: DocumentState) -> dict[str, Any]:
        template = prompt_loader.load("refiner")
        diagnostics = "\n".join(f"- {issue}" for issue in state["critique_issues"])
        refiner_prompt = render_prompt_template(
            template,
            {
                "diagnostics": diagnostics,
                "user_prompt": state["user_prompt"],
                "html": state["html"],
            },
        )
        raw_html = await asyncio.to_thread(llm.generate, refiner_prompt)
        sanitized = sanitize_generated_html(extract_html_block(raw_html))
        return {
            "html": sanitized,
            "iteration": state["iteration"] + 1,
        }

    def should_refine(state: DocumentState) -> str:
        if state["critique_issues"] and state["iteration"] < state["max_iterations"]:
            return "refine_html"
        return END

    graph = StateGraph(DocumentState)
    graph.add_node("plan_content", plan_content)
    graph.add_node("render_html", render_html)
    graph.add_node("visual_critic", visual_critic)
    graph.add_node("refine_html", refine_html)

    graph.set_entry_point("plan_content")
    graph.add_edge("plan_content", "render_html")
    graph.add_edge("render_html", "visual_critic")
    graph.add_conditional_edges(
        "visual_critic",
        should_refine,
        {"refine_html": "refine_html", END: END},
    )
    graph.add_edge("refine_html", "visual_critic")

    return graph.compile()
