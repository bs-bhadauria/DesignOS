from app.agents.workflow import build_document_workflow
from app.services.prompt_loader import PromptLoader
from app.services.llm.router import LLMRouter


class DocumentAgent:
    """
    AI Agent responsible for generating and self-refining
    document content using a LangGraph closed-loop workflow.
    """

    def __init__(
        self,
        prompt_loader: PromptLoader,
        llm: LLMRouter,
        max_iterations: int = 2,
    ):
        self.prompt_loader = prompt_loader
        self.llm = llm
        self.max_iterations = max_iterations
        self._workflow = build_document_workflow(prompt_loader=prompt_loader, llm=llm)

    async def generate(self, user_prompt: str, files: list = None) -> str:
        """
        Execute the closed-loop workflow:
        1. Content Outline Generation (JSON)
        2. Multimodal Visual HTML Rendering (Tailwind CSS)
        3. Playwright Visual Critic & Self-Healing Refinement
        """
        final_state = await self._workflow.ainvoke(
            {
                "user_prompt": user_prompt,
                "files": files or [],
                "json_outline": "",
                "html": "",
                "critique_issues": [],
                "iteration": 0,
                "max_iterations": self.max_iterations,
            }
        )
        return final_state["html"].strip()
