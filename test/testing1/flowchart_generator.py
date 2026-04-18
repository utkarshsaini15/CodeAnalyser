import tkinter as tk 
from tkinter import scrolledtext
from tkinter import ttk
import graphviz
import re
from PIL import Image, ImageTk

# --- 1) Token Specification (including STRING, <<, >>, %, and anything else as MISMATCH) ---
token_specification = [
    ('INT',      r'\bint\b'),
    ('MAIN',     r'\bmain\b'),
    ('IF',       r'\bif\b'),
    ('ELSE',     r'\belse\b'),
    ('WHILE',    r'\bwhile\b'),
    ('FOR',      r'\bfor\b'),
    ('DO',       r'\bdo\b'),
    ('RETURN',   r'\breturn\b'),
    ('ID',       r'[A-Za-z_][A-Za-z0-9_]*'),
    ('NUM',      r'\d+'),
    ('STRING',   r'\".*?\"'),                         
    ('OP',       r'==|!=|<=|>=|<<|>>|[+\-*/%=<>]'),    
    ('LPAREN',   r'\('),
    ('RPAREN',   r'\)'),
    ('LBRACE',   r'\{'),
    ('RBRACE',   r'\}'),
    ('SEMI',     r';'),
    ('SKIP',     r'[ \t\n]+'),
    ('MISMATCH', r'.'),
]

tok_regex = '|'.join(f'(?P<{name}>{pattern})' for name, pattern in token_specification)
get_token = re.compile(tok_regex).match

def lexer(code):
    """
    Convert source code text into a list of tokens.
    Each token is a dict: {'type': ..., 'value': ...}.
    """
    pos = 0
    tokens = []
    mo = get_token(code)
    while mo is not None:
        typ = mo.lastgroup
        if typ == 'SKIP':
            pass
        elif typ == 'MISMATCH':
            raise RuntimeError(f'Unexpected character {mo.group()} at position {pos}')
        else:
            val = mo.group(typ)
            tokens.append({'type': typ, 'value': val})
        pos = mo.end()
        mo = get_token(code, pos)
    return tokens

# --- 2) AST Node Definition ---

class ASTNode:
    def __init__(self, nodetype, value=None):
        self.type = nodetype
        self.value = value    # For many nodes (e.g. 'id', 'num', 'stmt', etc.)
        self.children = []    # Child ASTNodes
    def add_child(self, node):
        self.children.append(node)
    def __repr__(self, level=0):
        ret = "  " * level + f"{self.type}" + (f": {self.value}" if self.value else "") + "\n"
        for child in (self.children or []):
            if child:
                ret += child.__repr__(level + 1)
        return ret

# --- 3) Parser (handles var_decl, assign, if/else, loops, return, and generic stmt) ---

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def current(self):
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return {'type': 'EOF', 'value': None}

    def eat(self, token_type):
        """
        Consume the current token if it matches token_type; otherwise raise.
        """
        current = self.current()
        if current['type'] == token_type:
            self.pos += 1
            return current
        raise RuntimeError(f"Expected token type {token_type} but got {current['type']} ({current['value']})")

    def parse(self):
        return self.program()

    def program(self):
        node = ASTNode('program')
        node.add_child(self.function())
        return node

    def function(self):
        node = ASTNode('function')
        node.add_child(self.type_spec())
        main_tok = self.eat('MAIN')
        node.add_child(ASTNode('main', main_tok['value']))
        self.eat('LPAREN')
        self.eat('RPAREN')
        node.add_child(self.compound_stmt())
        return node

    def type_spec(self):
        tok = self.eat('INT')
        return ASTNode('type', tok['value'])

    def compound_stmt(self):
        """
        Parse { stmt* }
        """
        node = ASTNode('compound_stmt')
        self.eat('LBRACE')
        while self.current()['type'] in ('INT', 'ID', 'IF', 'RETURN', 'WHILE', 'FOR', 'DO'):
            node.add_child(self.stmt())
        self.eat('RBRACE')
        return node

    def stmt(self):
        """
        A statement can be:
          - var_decl  : 'int ID [= expr] ;'
          - assign    : 'ID = expr ;'
          - if_stmt   : 'if (expr) stmt [ else stmt ]'
          - while     : 'while (expr) stmt'
          - for       : 'for ( init; cond; update ) stmt'
          - do_while  : 'do stmt while (expr) ;'
          - return    : 'return expr ;'
          - generic   : any other sequence ending in semicolon (e.g. cin>>x;, cout<<"A";)
        """
        tok = self.current()
        if tok['type'] == 'INT':
            return self.var_decl()

        elif tok['type'] == 'ID':
            # Could be assignment (x = ...) or generic I/O or other statement
            next_tok = self.tokens[self.pos + 1] if (self.pos + 1) < len(self.tokens) else {'type': 'EOF'}
            if next_tok['type'] == 'OP' and next_tok['value'] == '=':
                return self.assign_stmt()
            else:
                # Generic "stmt" — collect everything until the next SEMI
                text_tokens = []
                while self.current()['type'] != 'SEMI' and self.current()['type'] != 'EOF':
                    text_tokens.append(self.current()['value'])
                    self.pos += 1
                if self.current()['type'] == 'SEMI':
                    text_tokens.append(self.eat('SEMI')['value'])
                raw_text = " ".join(text_tokens).strip()
                return ASTNode('stmt', raw_text)

        elif tok['type'] == 'IF':
            return self.if_stmt()

        elif tok['type'] == 'RETURN':
            return self.return_stmt()

        elif tok['type'] == 'WHILE':
            return self.while_stmt()

        elif tok['type'] == 'FOR':
            return self.for_stmt()

        elif tok['type'] == 'DO':
            return self.do_while_stmt()

        else:
            raise RuntimeError(f"Unexpected token in stmt(): {tok}")

    def var_decl(self):
        """
        Parse: int ID [= expr] ;
        """
        node = ASTNode('var_decl')
        node.add_child(self.type_spec())
        id_tok = self.eat('ID')
        node.add_child(ASTNode('id', id_tok['value']))
        if self.current()['type'] == 'OP' and self.current()['value'] == '=':
            self.eat('OP')
            node.add_child(self.expr())
        self.eat('SEMI')
        return node

    def assign_stmt(self):
        """
        Parse: ID = expr ;
        """
        node = ASTNode('assign')
        id_tok = self.eat('ID')
        node.add_child(ASTNode('id', id_tok['value']))
        self.eat('OP')  # '='
        node.add_child(self.expr())
        self.eat('SEMI')
        return node

    def if_stmt(self):
        """
        Parse: if ( expr ) stmt [ else stmt ]
        """
        node = ASTNode('if_stmt')
        self.eat('IF')
        self.eat('LPAREN')
        node.add_child(self.expr())
        self.eat('RPAREN')

        # "then" branch: either a compound or single stmt
        if self.current()['type'] == 'LBRACE':
            node.add_child(self.compound_stmt())
        else:
            node.add_child(self.stmt())

        # optional else
        if self.current()['type'] == 'ELSE':
            self.eat('ELSE')
            if self.current()['type'] == 'LBRACE':
                node.add_child(self.compound_stmt())
            else:
                node.add_child(self.stmt())

        return node

    def while_stmt(self):
        """
        Parse: while ( expr ) stmt
        """
        node = ASTNode('while')
        self.eat('WHILE')
        self.eat('LPAREN')
        node.add_child(self.expr())
        self.eat('RPAREN')
        if self.current()['type'] == 'LBRACE':
            node.add_child(self.compound_stmt())
        else:
            node.add_child(self.stmt())
        return node

    def for_stmt(self):
        """
        Parse: for ( init ; cond ; update ) stmt
        init   = var_decl or assign or empty
        cond   = expr or empty
        update = assign_expr or empty
        """
        node = ASTNode('for')
        self.eat('FOR')
        self.eat('LPAREN')

        # init clause
        if self.current()['type'] == 'INT':
            init_node = self.var_decl()
        elif self.current()['type'] == 'ID':
            init_node = self.assign_stmt()
        else:
            init_node = None
            self.eat('SEMI')
        node.add_child(init_node)

        # cond clause
        if self.current()['type'] != 'SEMI':
            cond_node = self.expr()
            self.eat('SEMI')
        else:
            cond_node = None
            self.eat('SEMI')
        node.add_child(cond_node)

        # update clause (no semicolon here)
        if self.current()['type'] == 'ID':
            upd_node = self.assign_expr()
        else:
            upd_node = None
        node.add_child(upd_node)

        self.eat('RPAREN')

        # body
        if self.current()['type'] == 'LBRACE':
            node.add_child(self.compound_stmt())
        else:
            node.add_child(self.stmt())

        return node

    def do_while_stmt(self):
        """
        Parse: do stmt while ( expr ) ;
        """
        node = ASTNode('do_while')
        self.eat('DO')
        if self.current()['type'] == 'LBRACE':
            node.add_child(self.compound_stmt())
        else:
            node.add_child(self.stmt())
        self.eat('WHILE')
        self.eat('LPAREN')
        node.add_child(self.expr())
        self.eat('RPAREN')
        self.eat('SEMI')
        return node

    def return_stmt(self):
        """
        Parse: return expr ;
        """
        node = ASTNode('return_stmt')
        self.eat('RETURN')
        node.add_child(self.expr())
        self.eat('SEMI')
        return node

    def assign_expr(self):
        """
        Parse a bare assignment expression (used in for‐loop update):
          ID = expr
        """
        node = ASTNode('assign')
        id_tok = self.eat('ID')
        node.add_child(ASTNode('id', id_tok['value']))
        self.eat('OP')  # '='
        node.add_child(self.expr())
        return node

    def expr(self):
        """
        expr → arith_expr ( (<|>|==|!=|<=|>=) arith_expr )?
        """
        node = self.arith_expr()
        if (self.current()['type'] == 'OP' and 
            self.current()['value'] in ('<', '>', '==', '!=', '<=', '>=')):
            op_tok = self.eat('OP')
            new_node = ASTNode('comparison', op_tok['value'])
            new_node.add_child(node)
            new_node.add_child(self.arith_expr())
            return new_node
        return node

    def arith_expr(self):
        """
        arith_expr → term ( (+|-) term )*
        """
        node = self.term()
        while self.current()['type'] == 'OP' and self.current()['value'] in ('+', '-'):
            op_tok = self.eat('OP')
            new_node = ASTNode('arith_expr', op_tok['value'])
            new_node.add_child(node)
            new_node.add_child(self.term())
            node = new_node
        return node

    def term(self):
        """
        term → factor ( (*|/|%) factor )*
        """
        node = self.factor()
        while self.current()['type'] == 'OP' and self.current()['value'] in ('*', '/', '%'):
            op_tok = self.eat('OP')
            new_node = ASTNode('term', op_tok['value'])
            new_node.add_child(node)
            new_node.add_child(self.factor())
            node = new_node
        return node

    def factor(self):
        tok = self.current()
        if tok['type'] == 'NUM':
            self.eat('NUM')
            return ASTNode('num', tok['value'])
        elif tok['type'] == 'ID':
            self.eat('ID')
            return ASTNode('id', tok['value'])
        elif tok['type'] == 'LPAREN':
            self.eat('LPAREN')
            node = self.expr()
            self.eat('RPAREN')
            return node
        else:
            raise RuntimeError(f"Unexpected factor token {tok}")

# --- 4) Semantic Analyzer (basic checks) ---

class SemanticAnalyzer:
    def __init__(self):
        self.symbols = set()
        self.errors = []

    def analyze(self, node):
        method_name = 'visit_' + node.type
        visitor = getattr(self, method_name, self.generic_visit)
        visitor(node)

    def generic_visit(self, node):
        for child in (node.children or []):
            if child:
                self.analyze(child)

    def visit_var_decl(self, node):
        id_node = node.children[1]
        var_name = id_node.value
        if var_name in self.symbols:
            self.errors.append(f"Semantic Error: Variable '{var_name}' already declared")
        else:
            self.symbols.add(var_name)
        if len(node.children) == 3:
            self.analyze(node.children[2])

    def visit_assign(self, node):
        id_node = node.children[0]
        var_name = id_node.value
        if var_name not in self.symbols:
            self.errors.append(f"Semantic Error: Variable '{var_name}' used before declaration")
        self.analyze(node.children[1])

    def visit_id(self, node):
        var_name = node.value
        if var_name not in self.symbols:
            self.errors.append(f"Semantic Error: Variable '{var_name}' used before declaration")

    def visit_if_stmt(self, node):
        self.analyze(node.children[0])
        self.analyze(node.children[1])
        if len(node.children) == 3:
            self.analyze(node.children[2])

    def visit_while(self, node):
        self.analyze(node.children[0])
        self.analyze(node.children[1])

    def visit_for(self, node):
        if node.children[0]:
            self.analyze(node.children[0])
        if node.children[1]:
            self.analyze(node.children[1])
        if node.children[2]:
            self.analyze(node.children[2])
        self.analyze(node.children[3])

    def visit_do_while(self, node):
        self.analyze(node.children[0])
        self.analyze(node.children[1])

    def visit_return_stmt(self, node):
        self.analyze(node.children[0])

# --- 5) Flowchart Generator (diamonds for if/loops, boxes for everything else) ---

class FlowchartGenerator:
    def __init__(self):
        self.dot = graphviz.Digraph('flowchart', format='png')
        self.dot.attr(rankdir='TB')  # Top→Bottom
        self.node_count = 0
        self.last_node = None
        self.merge_stack = []

    def _new_node_id(self):
        self.node_count += 1
        return f'node{self.node_count}'

    def _formatter(self, node):
        """
        Provide a short label for each ASTNode:
          - var_decl: "int x = 5" or "int x"
          - assign:   "x = expr"
          - return_stmt: "return expr"
          - stmt:     raw statement text (e.g. "cin >> x;")
          - if_stmt:  "if (cond)"
          - while:    "while (cond)"
          - for:      "for (init; cond; update)"
          - do_while: "do … while"
        """
        if node.type == 'var_decl':
            var_type = node.children[0].value
            var_name = node.children[1].value
            if len(node.children) == 3:
                expr = self._expr_to_str(node.children[2])
                return f"{var_type} {var_name} = {expr}"
            return f"{var_type} {var_name}"

        elif node.type == 'assign':
            var_name = node.children[0].value
            expr = self._expr_to_str(node.children[1])
            return f"{var_name} = {expr}"

        elif node.type == 'return_stmt':
            expr = self._expr_to_str(node.children[0])
            return f"return {expr}"

        elif node.type == 'stmt':
            return node.value  # raw text including trailing semicolon

        elif node.type == 'if_stmt':
            cond = self._expr_to_str(node.children[0])
            return f"if ({cond})"

        elif node.type == 'while':
            cond = self._expr_to_str(node.children[0])
            return f"while ({cond})"

        elif node.type == 'for':
            init = node.children[0]
            cond = node.children[1]
            upd = node.children[2]
            parts = []
            parts.append(self._formatter(init) if init else "")
            parts.append(self._expr_to_str(cond) if cond else "")
            parts.append(self._formatter(upd) if upd else "")
            return "for (" + "; ".join(parts) + ")"

        elif node.type == 'do_while':
            return "do … while"

        else:
            return str(node.type)

    def _expr_to_str(self, node):
        """Convert an expression subtree into a single string."""
        if not node:
            return ""
        if node.type == 'num':
            return node.value
        elif node.type == 'id':
            return node.value
        elif node.type in ('comparison', 'arith_expr', 'term'):
            left = self._expr_to_str(node.children[0])
            right = self._expr_to_str(node.children[1])
            return f"{left} {node.value} {right}"
        else:
            return str(node.type)

    def generate(self, ast):
        """
        Build the Graphviz Digraph:
          Start → … → End
        """
        start_id = self._new_node_id()
        self.dot.node(start_id, "Start", shape="oval")
        self.last_node = start_id

        self._process_node(ast)

        end_id = self._new_node_id()
        self.dot.node(end_id, "End", shape="oval")
        if self.last_node:
            self.dot.edge(self.last_node, end_id)

        return self.dot

    def _make_invisible_merge(self):
        """
        Create an invisible “merge‐point” so that multiple incoming arrows look like one.
        """
        merge_id = self._new_node_id()
        self.dot.node(merge_id, "", shape="point", width="0.01", style="invis")
        return merge_id

    def _process_node(self, node):
        """
        Recursively walk the AST and create nodes/edges:
          - process 'var_decl', 'assign', 'return_stmt', 'stmt'  as boxes
          - 'if_stmt', 'while', 'for', 'do_while' as diamonds + proper edges
        """

        if node.type in ('program', 'function', 'compound_stmt'):
            for child in (node.children or []):
                if child:
                    self._process_node(child)

        elif node.type in ('var_decl', 'assign', 'return_stmt', 'stmt'):
            # Create a box for this node
            box_id = self._new_node_id()
            label = self._formatter(node)
            self.dot.node(box_id, label, shape="box")
            if self.last_node:
                self.dot.edge(self.last_node, box_id)
            self.last_node = box_id

        elif node.type == 'if_stmt':
            # 1) Decision diamond
            decision_id = self._new_node_id()
            self.dot.node(decision_id, self._formatter(node), shape="diamond")
            if self.last_node:
                self.dot.edge(self.last_node, decision_id)

            # 2) THEN branch
            before_then = self.node_count
            self.last_node = decision_id
            self._process_node(node.children[1])
            then_end = self.last_node
            then_entry = f'node{before_then + 1}'

            # 3) ELSE branch?
            if len(node.children) == 3:
                before_else = self.node_count
                self.last_node = decision_id
                self._process_node(node.children[2])
                else_end = self.last_node
                else_entry = f'node{before_else + 1}'

                merge_id = self._make_invisible_merge()
                self.merge_stack.append(merge_id)

                self.dot.edge(then_end, merge_id)
                self.dot.edge(else_end, merge_id)
                self.dot.edge(decision_id, then_entry, label="true")
                self.dot.edge(decision_id, else_entry, label="false")

                self.last_node = merge_id

            else:
                # No ELSE: reuse existing merge if possible
                reused = False
                if self.merge_stack and then_end == self.merge_stack[-1]:
                    merge_id = then_end
                    reused = True
                else:
                    merge_id = self._make_invisible_merge()
                    self.merge_stack.append(merge_id)

                if not reused:
                    self.dot.edge(then_end, merge_id)
                self.dot.edge(decision_id, then_entry, label="true")
                self.dot.edge(decision_id, merge_id,   label="false")

                self.last_node = merge_id

        elif node.type == 'while':
            # 1) Condition diamond
            cond_id = self._new_node_id()
            self.dot.node(cond_id, self._formatter(node), shape="diamond")
            if self.last_node:
                self.dot.edge(self.last_node, cond_id)

            # 2) Body: suppress auto-edge
            before_body = self.node_count
            self.last_node = None
            self._process_node(node.children[1])
            body_end = self.last_node

            # 3) True → body entry
            body_entry = f'node{before_body + 1}'
            self.dot.edge(cond_id, body_entry, label="true")

            # 4) Loop back
            self.dot.edge(body_end, cond_id)

            # 5) False → merge
            merge_id = self._make_invisible_merge()
            self.dot.edge(cond_id, merge_id, label="false")

            self.last_node = merge_id

        elif node.type == 'for':
            # (a) Init clause
            init_node = node.children[0]
            if init_node:
                self._process_node(init_node)

            # (b) Condition diamond
            cond_id = self._new_node_id()
            cond_label = self._expr_to_str(node.children[1]) if node.children[1] else ""
            self.dot.node(cond_id, f"for_cond ({cond_label})", shape="diamond")
            if self.last_node:
                self.dot.edge(self.last_node, cond_id)

            # (c) Body: suppress auto-edge
            before_body = self.node_count
            self.last_node = None
            self._process_node(node.children[3])
            body_end = self.last_node

            # (d) True → body entry
            body_entry = f'node{before_body + 1}'
            self.dot.edge(cond_id, body_entry, label="true")

            # (e) Update clause
            upd_node = node.children[2]
            if upd_node:
                upd_id = self._new_node_id()
                self.dot.node(upd_id, self._formatter(upd_node), shape="box")
                self.dot.edge(body_end, upd_id)
                self.dot.edge(upd_id, cond_id)
            else:
                self.dot.edge(body_end, cond_id)

            # (f) False → merge
            merge_id = self._make_invisible_merge()
            self.dot.edge(cond_id, merge_id, label="false")

            self.last_node = merge_id

        elif node.type == 'do_while':
            # (1) Body first (auto-link from previous last_node)
            before_body = self.node_count
            self._process_node(node.children[0])
            body_end = self.last_node

            # (2) Condition diamond
            cond_id = self._new_node_id()
            cond_label = self._expr_to_str(node.children[1])
            self.dot.node(cond_id, f"while ({cond_label})", shape="diamond")
            self.dot.edge(body_end, cond_id)

            # (3) True → back to body entry
            body_entry = f'node{before_body + 1}'
            self.dot.edge(cond_id, body_entry, label="true")

            # (4) False → merge
            merge_id = self._make_invisible_merge()
            self.dot.edge(cond_id, merge_id, label="false")

            self.last_node = merge_id

        elif node.type in ('type', 'main'):
            return

        else:
            # Generic recursion for any other node
            for child in (node.children or []):
                if child:
                    self._process_node(child)

# --- 6) Tkinter GUI Application ---

class CodeToASTApp:
    def __init__(self, root):
        self.root = root
        root.title("C/C++-style Parser & Flowchart")

        # Notebook (tabs)
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # Tab 1: Code Input
        self.input_frame = tk.Frame(self.notebook)
        self.notebook.add(self.input_frame, text="Code Input")

        self.input_text = scrolledtext.ScrolledText(
            self.input_frame, width=70, height=15
        )
        self.input_text.pack(fill=tk.BOTH, expand=True)

        self.btn_frame = tk.Frame(self.input_frame)
        self.btn_frame.pack(fill=tk.X)

        self.parse_btn = tk.Button(
            self.btn_frame, text="Parse & Analyze", command=self.parse_code
        )
        self.parse_btn.pack(side=tk.LEFT, padx=5, pady=5)

        self.flowchart_btn = tk.Button(
            self.btn_frame, text="Generate Flowchart", command=self.generate_flowchart
        )
        self.flowchart_btn.pack(side=tk.LEFT, padx=5, pady=5)

        # Tab 2: Analysis Output
        self.analysis_frame = tk.Frame(self.notebook)
        self.notebook.add(self.analysis_frame, text="Analysis")

        self.output_text = scrolledtext.ScrolledText(
            self.analysis_frame, width=70, height=25
        )
        self.output_text.pack(fill=tk.BOTH, expand=True)

        # Tab 3: Flowchart Display
        self.flowchart_frame = tk.Frame(self.notebook)
        self.notebook.add(self.flowchart_frame, text="Flowchart")
        self.flowchart_canvas = None

        # Sample code inserted by default
        sample_code = """\
int main() {
    int x;
    cin >> x;
    if (x >= 10) {
        if ((x / 2) * 2 == x)
            cout << "A";
        else
            cout << "B";
    } else {
        cout << "C";
    }
    return 0;
}
"""
        self.input_text.insert(tk.END, sample_code)
        self.last_ast = None

    def parse_code(self):
        """Lex, parse, and run semantic analysis on the input code."""
        self.output_text.delete("1.0", tk.END)
        code = self.input_text.get("1.0", tk.END)
        try:
            tokens = lexer(code)
            self.output_text.insert(tk.END, "Tokens:\n")
            self.output_text.insert(
                tk.END,
                " ".join(f"{t['type']}:{t['value']}" for t in tokens) + "\n\n"
            )

            parser = Parser(tokens)
            ast = parser.parse()
            self.last_ast = ast
            self.output_text.insert(tk.END, "AST:\n")
            self.output_text.insert(tk.END, repr(ast) + "\n")

            analyzer = SemanticAnalyzer()
            analyzer.analyze(ast)
            if analyzer.errors:
                self.output_text.insert(tk.END, "Semantic Errors:\n")
                for err in analyzer.errors:
                    self.output_text.insert(tk.END, err + "\n")
            else:
                self.output_text.insert(tk.END, "No semantic errors detected.\n")

            # Switch to “Analysis” tab
            self.notebook.select(1)

        except Exception as e:
            self.output_text.insert(tk.END, f"Error: {e}\n")
            self.last_ast = None

    def generate_flowchart(self):
        """Generate a PNG flowchart for the last‐parsed AST and display it."""
        if not self.last_ast:
            self.parse_code()
            if not self.last_ast:
                return

        try:
            flowchart_gen = FlowchartGenerator()
            dot = flowchart_gen.generate(self.last_ast)

            try:
                dot.render('flowchart', format='png', cleanup=True)
                self._display_flowchart('flowchart.png')
                self.notebook.select(2)
            except Exception as e:
                # If PNG rendering fails, show the raw DOT and error
                self.output_text.insert(tk.END, "\nFlowchart DOT Source:\n")
                self.output_text.insert(tk.END, dot.source)
                self.output_text.insert(
                    tk.END,
                    "\n\nNote: Failed to render flowchart image. Error: "
                    + str(e) +
                    "\nMake sure Graphviz is installed: https://graphviz.org/download/"
                )
                self.notebook.select(1)

        except Exception as e:
            self.output_text.insert(tk.END, f"\nError generating flowchart: {e}\n")
            self.notebook.select(1)

    def _display_flowchart(self, filename):
        """Load the generated PNG and display it in a scrollable canvas."""
        if self.flowchart_canvas:
            self.flowchart_canvas.destroy()

        canvas_frame = tk.Frame(self.flowchart_frame)
        canvas_frame.pack(fill=tk.BOTH, expand=True)

        h_scrollbar = tk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)

        v_scrollbar = tk.Scrollbar(canvas_frame)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.flowchart_canvas = tk.Canvas(
            canvas_frame,
            xscrollcommand=h_scrollbar.set,
            yscrollcommand=v_scrollbar.set
        )
        self.flowchart_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        h_scrollbar.config(command=self.flowchart_canvas.xview)
        v_scrollbar.config(command=self.flowchart_canvas.yview)

        img = Image.open(filename)
        self.flowchart_img = ImageTk.PhotoImage(img)
        self.flowchart_canvas.create_image(0, 0, image=self.flowchart_img, anchor=tk.NW)
        self.flowchart_canvas.config(scrollregion=self.flowchart_canvas.bbox(tk.ALL))

# --- 7) Main Program ---

if __name__ == "__main__":
    # Ensure Graphviz is installed
    try:
        import graphviz
    except ImportError:
        print("Graphviz Python package not found. Attempting to install…")
        try:
            import pip
            pip.main(['install', 'graphviz'])
            import graphviz
            print("Graphviz package installed.")
        except Exception as e:
            print(f"Failed to install Graphviz Python package: {e}")
            print("Please run: pip install graphviz")
            print("Also install the Graphviz binary on your system:")
            print("- Windows: https://graphviz.org/download/")
            print("- macOS: brew install graphviz")
            print("- Linux: apt-get install graphviz")
            print("Flowchart rendering will not work without it.")

    root = tk.Tk()
    app = CodeToASTApp(root)
    root.mainloop()
