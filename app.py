# app.py — Flask backend serving the web UI and all API endpoints.
# Integrates parser engine + AI engine into a single web application.

import os
import traceback
from flask import Flask, render_template, request, jsonify

from parser_engine.lexer import lexer
from parser_engine.parser_module import Parser
from parser_engine.semantic import SemanticAnalyzer
from parser_engine.flowchart import MermaidFlowchartGenerator
from parser_engine.tac import TACGenerator
from parser_engine.metrics import compute_metrics

from ai_engine import gemini_service

app = Flask(__name__)

# Read Gemini key from env if set
ENV_API_KEY = os.environ.get('GEMINI_API_KEY', '')


def _get_key():
    """Return API key from request header or env."""
    return request.headers.get('X-API-Key', '') or ENV_API_KEY


# ── Page ────────────────────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')


# ── Core: Parse code → AST → flowchart + TAC + metrics ─────────

@app.route('/api/parse', methods=['POST'])
def api_parse():
    data = request.get_json(force=True)
    code = data.get('code', '')

    try:
        tokens = lexer(code)
        token_list = [{'type': t['type'], 'value': t['value']} for t in tokens]

        parser = Parser(tokens)
        ast = parser.parse()

        # Semantic analysis
        sem = SemanticAnalyzer()
        sem.analyze(ast)

        # Flowchart (Mermaid)
        fc = MermaidFlowchartGenerator()
        mermaid_code, node_data = fc.generate(ast)

        # TAC
        tac_gen = TACGenerator()
        tac_lines = tac_gen.generate(ast)

        # Metrics
        metrics = compute_metrics(ast, code)

        return jsonify({
            'success': True,
            'tokens': token_list,
            'ast': ast.to_dict(),
            'ast_text': repr(ast),
            'mermaid': mermaid_code,
            'node_data': node_data,
            'tac': tac_lines,
            'metrics': metrics,
            'semantic_errors': sem.errors,
            'semantic_warnings': sem.warnings,
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 400


# ── AI: Generate code from natural language ─────────────────────

@app.route('/api/generate', methods=['POST'])
def api_generate():
    data = request.get_json(force=True)
    description = data.get('description', '')
    key = _get_key()

    if not key:
        return jsonify({'success': False, 'error': 'Gemini API key not provided. Set it in Settings.'}), 400

    try:
        code = gemini_service.generate_code(description, key)
        return jsonify({'success': True, 'code': code})
    except Exception as e:
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


# ── AI: Explain flowchart nodes ─────────────────────────────────

@app.route('/api/explain', methods=['POST'])
def api_explain():
    data = request.get_json(force=True)
    code = data.get('code', '')
    labels = data.get('labels', [])
    key = _get_key()

    if not key:
        return jsonify({'success': False, 'error': 'Gemini API key not provided.'}), 400

    try:
        explanations = gemini_service.explain_nodes(code, labels, key)
        return jsonify({'success': True, 'explanations': explanations})
    except Exception as e:
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


# ── AI: Code review / bug detection ────────────────────────────

@app.route('/api/review', methods=['POST'])
def api_review():
    data = request.get_json(force=True)
    code = data.get('code', '')
    key = _get_key()

    if not key:
        return jsonify({'success': False, 'error': 'Gemini API key not provided.'}), 400

    try:
        issues = gemini_service.review_code(code, key)
        return jsonify({'success': True, 'issues': issues})
    except Exception as e:
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


# ── AI: Generate test cases ────────────────────────────────────

@app.route('/api/tests', methods=['POST'])
def api_tests():
    data = request.get_json(force=True)
    code = data.get('code', '')
    key = _get_key()

    if not key:
        return jsonify({'success': False, 'error': 'Gemini API key not provided.'}), 400

    try:
        tests = gemini_service.generate_tests(code, key)
        return jsonify({'success': True, 'tests': tests})
    except Exception as e:
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


# ── AI: Optimisation suggestions ───────────────────────────────

@app.route('/api/optimize', methods=['POST'])
def api_optimize():
    data = request.get_json(force=True)
    code = data.get('code', '')
    key = _get_key()

    if not key:
        return jsonify({'success': False, 'error': 'Gemini API key not provided.'}), 400

    try:
        suggestions = gemini_service.suggest_optimizations(code, key)
        return jsonify({'success': True, 'suggestions': suggestions})
    except Exception as e:
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, port=5000)
