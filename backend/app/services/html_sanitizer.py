import re

# Strip dangerous embedded containers and javascript: / vbscript: URIs
_DANGEROUS_CONTAINER_RE = re.compile(
    r"<\s*(iframe|object|embed|applet|base|meta\s+http-equiv\s*=\s*['\"]?refresh)[^>]*>.*?</\s*\1\s*>|"
    r"<\s*(iframe|object|embed|applet|base|meta\s+http-equiv\s*=\s*['\"]?refresh)[^>]*/?>",
    re.IGNORECASE | re.DOTALL,
)
_FORM_TAG_RE = re.compile(r"<\s*/?\s*form\b[^>]*>", re.IGNORECASE)
_JS_URI_RE = re.compile(r"""(\s(?:href|src|action|formaction)\s*=\s*['"]?)\s*(?:javascript|vbscript):[^'">\s]*""", re.IGNORECASE)


def sanitize_generated_html(html: str) -> str:
    """
    Sanitize LLM-generated HTML before returning it to the client:
    - Removes embedded <iframe>, <object>, <embed>, <applet>, <base>, <meta http-equiv="refresh">
    - Removes <form> tags to prevent phishing/credential harvesting
    - Neutralizes javascript:/vbscript: URIs
    Note: Preserves Tailwind CDN, Google Fonts, inline SVG, and the slide navigation <script>,
    while the frontend iframe adds `sandbox="allow-scripts"` for origin isolation.
    """
    if not html:
        return ""
    cleaned = _DANGEROUS_CONTAINER_RE.sub("", html)
    cleaned = _FORM_TAG_RE.sub("", cleaned)
    cleaned = _JS_URI_RE.sub(r"\1#", cleaned)
    return cleaned.strip()


def render_prompt_template(template: str, variables: dict[str, str]) -> str:
    """
    Single-pass placeholder substitution ({{key}}) so user-supplied text
    containing other placeholder names cannot trigger secondary replacements.
    """
    if not variables:
        return template

    pattern = re.compile(
        r"\{\{(" + "|".join(re.escape(k) for k in variables.keys()) + r")\}\}"
    )
    return pattern.sub(lambda m: variables[m.group(1)], template)
