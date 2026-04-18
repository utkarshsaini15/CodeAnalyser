# metrics.py — Code complexity metrics calculated from the AST
# All metrics are computed locally (no API calls needed).

import math
from .ast_nodes import ASTNode


def compute_metrics(ast, source_code=''):
    """Return a dict of code-quality metrics derived from the AST and source."""

    m = {
        'cyclomatic_complexity': 1,
        'max_nesting_depth': 0,
        'total_nodes': 0,
        'variable_count': 0,
        'loop_count': 0,
        'branch_count': 0,
        'loc': 0,
        'blank_lines': 0,
        'comment_lines': 0,
        'code_lines': 0,
        'function_count': 0,
        'maintainability_index': 100,
        'health_score': 100,
    }

    # ── LOC breakdown ───────────────────────────────────────────
    if source_code:
        lines = source_code.splitlines()
        m['loc'] = len(lines)
        for line in lines:
            stripped = line.strip()
            if not stripped:
                m['blank_lines'] += 1
            elif stripped.startswith('//') or stripped.startswith('/*') or stripped.startswith('*'):
                m['comment_lines'] += 1
            else:
                m['code_lines'] += 1

    # ── AST walk ────────────────────────────────────────────────
    variables = set()

    def walk(node, depth=0):
        if not node:
            return
        m['total_nodes'] += 1
        t = node.type

        if t == 'function':
            m['function_count'] += 1

        if t == 'var_decl' and len(node.children) >= 2:
            variables.add(node.children[1].value)

        # Decision points increase cyclomatic complexity
        if t in ('if_stmt', 'while', 'for', 'do_while', 'case'):
            m['cyclomatic_complexity'] += 1

        # Logical operators also add decision paths
        if t in ('logic_and', 'logic_or'):
            m['cyclomatic_complexity'] += 1

        if t in ('if_stmt',):
            m['branch_count'] += 1
        if t == 'switch':
            m['branch_count'] += 1

        if t in ('while', 'for', 'do_while'):
            m['loop_count'] += 1

        # Track nesting depth for control structures
        if t in ('if_stmt', 'while', 'for', 'do_while', 'switch'):
            new_depth = depth + 1
            m['max_nesting_depth'] = max(m['max_nesting_depth'], new_depth)
        else:
            new_depth = depth

        for child in (node.children or []):
            if child:
                walk(child, new_depth)

    walk(ast)
    m['variable_count'] = len(variables)

    # ── Maintainability Index (simplified Microsoft formula) ───
    V = max(m['total_nodes'], 1)    # Halstead volume proxy
    G = m['cyclomatic_complexity']
    L = max(m['code_lines'], 1)
    try:
        mi = 171 - 5.2 * math.log(V) - 0.23 * G - 16.2 * math.log(L)
        mi = max(0, min(100, mi))
    except (ValueError, ZeroDivisionError):
        mi = 50
    m['maintainability_index'] = round(mi)

    # ── Health score (composite) ────────────────────────────────
    score = 100
    if m['cyclomatic_complexity'] > 10:
        score -= 15
    elif m['cyclomatic_complexity'] > 5:
        score -= 5

    if m['max_nesting_depth'] > 4:
        score -= 20
    elif m['max_nesting_depth'] > 3:
        score -= 10

    score = max(0, min(100, int(score * (mi / 100))))
    m['health_score'] = score

    return m
