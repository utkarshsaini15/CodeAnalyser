# lexer.py — Tokeniser for C/C++ subset
# Supports: keywords, identifiers, numbers (int & float), strings,
#           operators (including <<, >>), comments (// and /* */), punctuation.

import re

# Token specification — order matters (first match wins)
token_specification = [
    # Comments (skipped)
    ('BLOCK_COMMENT', r'/\*[\s\S]*?\*/'),
    ('LINE_COMMENT',  r'//[^\n]*'),

    # Keywords
    ('INT',      r'\bint\b'),
    ('FLOAT_KW', r'\bfloat\b'),
    ('DOUBLE',   r'\bdouble\b'),
    ('STRING_KW',r'\bstring\b'),
    ('CHAR_KW',  r'\bchar\b'),
    ('VOID',     r'\bvoid\b'),
    ('MAIN',     r'\bmain\b'),
    ('IF',       r'\bif\b'),
    ('ELSE',     r'\belse\b'),
    ('WHILE',    r'\bwhile\b'),
    ('FOR',      r'\bfor\b'),
    ('DO',       r'\bdo\b'),
    ('RETURN',   r'\breturn\b'),
    ('SWITCH',   r'\bswitch\b'),
    ('CASE',     r'\bcase\b'),
    ('DEFAULT',  r'\bdefault\b'),
    ('BREAK',    r'\bbreak\b'),
    ('CONTINUE', r'\bcontinue\b'),
    ('BOOL_KW',  r'\bbool\b'),
    ('TRUE',     r'\btrue\b'),
    ('FALSE',    r'\bfalse\b'),

    # Literals
    ('FLOAT_NUM', r'\d+\.\d+'),
    ('NUM',       r'\d+'),
    ('STRING',    r'\".*?\"'),
    ('CHAR_LIT',  r"\'.*?\'"),

    # Identifiers
    ('ID',       r'[A-Za-z_][A-Za-z0-9_]*'),

    # Operators (multi-char first)
    ('OP',       r'==|!=|<=|>=|&&|\|\||<<|>>|\+\+|--|[+\-*/%=<>!&|^~]'),

    # Punctuation
    ('LPAREN',   r'\('),
    ('RPAREN',   r'\)'),
    ('LBRACE',   r'\{'),
    ('RBRACE',   r'\}'),
    ('LBRACKET', r'\['),
    ('RBRACKET', r'\]'),
    ('SEMI',     r';'),
    ('COMMA',    r','),
    ('COLON',    r':'),
    ('DOT',      r'\.'),
    ('HASH',     r'#'),

    # Whitespace (skipped)
    ('SKIP',     r'[ \t\n\r]+'),

    # Catch-all
    ('MISMATCH', r'.'),
]

tok_regex = '|'.join(f'(?P<{name}>{pattern})' for name, pattern in token_specification)
get_token = re.compile(tok_regex).match


def lexer(code):
    """
    Convert source code text into a list of token dicts.
    Each token: {'type': str, 'value': str}
    Skips whitespace, line comments, and block comments.
    Preprocessor lines (#include …) are collected as a single PREPROCESSOR token.
    """
    tokens = []
    pos = 0
    mo = get_token(code)
    while mo is not None:
        typ = mo.lastgroup
        val = mo.group(typ)

        if typ in ('SKIP', 'LINE_COMMENT', 'BLOCK_COMMENT'):
            pass  # skip whitespace and comments
        elif typ == 'HASH':
            # Consume entire preprocessor line (e.g. #include <…>)
            end = code.find('\n', mo.end())
            if end == -1:
                end = len(code)
            pp_text = code[mo.start():end].strip()
            tokens.append({'type': 'PREPROCESSOR', 'value': pp_text})
            pos = end
            mo = get_token(code, pos)
            continue
        elif typ == 'MISMATCH':
            # Silently skip unrecognised characters instead of crashing
            pass
        else:
            tokens.append({'type': typ, 'value': val})

        pos = mo.end()
        mo = get_token(code, pos)

    return tokens
