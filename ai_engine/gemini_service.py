# gemini_service.py — Wrapper around Google Gemini API (new google-genai SDK)
# Provides: code generation from English, node explanations,
#           code review / bug detection, test case generation, and
#           code optimisation suggestions.

import json
import traceback

try:
    from google import genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


def _get_client(api_key):
    """Create and return a GenAI client."""
    if not GEMINI_AVAILABLE:
        raise RuntimeError('google-genai package is not installed. Run: pip install google-genai')
    if not api_key:
        raise RuntimeError('Gemini API key not provided')
    return genai.Client(api_key=api_key)


# Models to try in order — each has separate quota limits
FALLBACK_MODELS = [
    'gemini-2.5-flash',
    'gemini-2.0-flash',
    'gemini-2.0-flash-lite',
    'gemini-2.5-flash-lite',
]


def _call_gemini(api_key, prompt):
    """Make a Gemini API call with automatic model fallback.
    
    Tries gemini-2.0-flash first. If rate-limited (429), automatically
    falls back to gemini-1.5-flash, then gemini-1.5-flash-8b.
    Each model has its own separate quota on the free tier.
    """
    import time
    client = _get_client(api_key)
    last_error = None

    for model_name in FALLBACK_MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            return response.text
        except Exception as e:
            error_msg = str(e)
            last_error = e
            # If it's a rate limit error, try the next model
            if '429' in error_msg or 'quota' in error_msg.lower() or 'rate' in error_msg.lower():
                print(f'[AI] {model_name} rate-limited, trying next model...')
                time.sleep(2)  # Small delay before trying next
                continue
            elif '403' in error_msg or 'permission' in error_msg.lower():
                raise RuntimeError('Invalid API key or access denied. Check your key in Settings.')
            elif '404' in error_msg:
                # Model not available, try next
                continue
            else:
                short = error_msg[:200] if len(error_msg) > 200 else error_msg
                raise RuntimeError(f'Gemini API error: {short}')

    # All models failed
    raise RuntimeError('All models rate-limited. Please wait 1-2 minutes and try again, or generate a new API key at aistudio.google.com.')


def _parse_json(text):
    """Extract JSON from a response that may be wrapped in ```json``` markers."""
    text = text.strip()
    if text.startswith('```'):
        # Remove code fences
        lines = text.split('\n')
        # Skip first line (```json) and last line (```)
        inner_lines = []
        started = False
        for line in lines:
            if line.strip().startswith('```') and not started:
                started = True
                continue
            elif line.strip() == '```':
                break
            elif started:
                inner_lines.append(line)
        text = '\n'.join(inner_lines).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


# ── 1. Generate code from English description ──────────────────

def generate_code(description, api_key):
    """Return C++ code generated from a natural-language description."""
    prompt = f"""You are a C++ code generator. Generate a simple, complete C++ program
that does the following:

{description}

Rules:
- The program MUST have an int main() function.
- Use basic constructs only: if/else, for, while, do-while, switch-case.
- Include cin/cout for I/O.
- Include necessary #include headers.
- Keep it concise (under 50 lines).
- Do NOT add explanations — return ONLY the code.
- Wrap the code in ```cpp ... ``` markers."""

    text = _call_gemini(api_key, prompt)

    # Extract code block
    if '```cpp' in text:
        text = text.split('```cpp')[1].split('```')[0]
    elif '```c++' in text:
        text = text.split('```c++')[1].split('```')[0]
    elif '```' in text:
        text = text.split('```')[1].split('```')[0]

    return text.strip()


# ── 2. Explain flowchart nodes ─────────────────────────────────

def explain_nodes(code, node_labels, api_key):
    """Return a dict mapping each label to a plain-English explanation."""
    labels_text = '\n'.join(f'{i+1}. {lbl}' for i, lbl in enumerate(node_labels))
    prompt = f"""You are a programming tutor explaining code to a beginner.

Here is the full program:
```cpp
{code}
```

Below are individual code fragments extracted from the program's flowchart.
For EACH fragment, provide a short (1 sentence), beginner-friendly explanation.

Fragments:
{labels_text}

Return your answer as a JSON object mapping the fragment number (as string) to
its explanation. Example: {{"1": "Declares an integer variable x", "2": "Checks if x is positive"}}
Return ONLY the JSON — no markdown, no extra text."""

    text = _call_gemini(api_key, prompt)
    data = _parse_json(text)

    if not data or not isinstance(data, dict):
        data = {}

    # Map back to labels
    result = {}
    for i, lbl in enumerate(node_labels):
        key = str(i + 1)
        result[lbl] = data.get(key, '')
    return result


# ── 3. AI code review / bug detection ──────────────────────────

def review_code(code, api_key):
    """Return a list of issue dicts with type, message, line (optional), severity."""
    prompt = f"""You are an expert C++ code reviewer. Analyse the following code and
find bugs, code smells, and potential issues.

```cpp
{code}
```

For each issue found, return a JSON array of objects with these fields:
- "type": one of "bug", "warning", "suggestion", "info"
- "severity": one of "high", "medium", "low"
- "message": a clear, concise description of the issue
- "line": approximate line number (integer) or null
- "fix": a suggested fix (short string) or null

Return ONLY the JSON array — no markdown, no extra text.
If the code is perfect, return an empty array: []"""

    text = _call_gemini(api_key, prompt)
    issues = _parse_json(text)

    if not issues or not isinstance(issues, list):
        issues = []
    return issues


# ── 4. Generate test cases ─────────────────────────────────────

def generate_tests(code, api_key):
    """Return a list of test-case dicts with input, expected_output, description."""
    prompt = f"""Analyse this C++ program and generate test cases for it.

```cpp
{code}
```

Generate 5-8 test cases including edge cases. For each test case, return:
- "description": what the test checks
- "input": the stdin input to provide (string)
- "expected_output": the expected stdout output (string)
- "type": one of "normal", "edge", "boundary"

Return ONLY a JSON array of objects — no markdown, no extra text."""

    text = _call_gemini(api_key, prompt)
    tests = _parse_json(text)

    if not tests or not isinstance(tests, list):
        tests = []
    return tests


# ── 5. Optimisation suggestions ────────────────────────────────

def suggest_optimizations(code, api_key):
    """Return a list of optimisation suggestion dicts."""
    prompt = f"""Analyse this C++ program for performance and readability improvements.

```cpp
{code}
```

For each suggestion, return:
- "category": one of "performance", "readability", "best_practice", "security"
- "message": clear description of the improvement
- "impact": one of "high", "medium", "low"
- "current": the current problematic code snippet (short)
- "improved": the improved version (short)

Return ONLY a JSON array — no markdown, no extra text.
If no improvements are needed, return: []"""

    text = _call_gemini(api_key, prompt)
    suggestions = _parse_json(text)

    if not suggestions or not isinstance(suggestions, list):
        suggestions = []
    return suggestions
