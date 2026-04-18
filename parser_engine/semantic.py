# semantic.py — Semantic analyser
# Checks: variable redeclaration, use-before-declaration,
#         type compatibility for assignments and expressions.

from .ast_nodes import ASTNode


class SemanticAnalyzer:
    def __init__(self):
        self.symbols = {}   # name → type
        self.errors = []
        self.warnings = []

    def analyze(self, node):
        method = getattr(self, f'visit_{node.type}', self.generic_visit)
        return method(node)

    def generic_visit(self, node):
        for child in (node.children or []):
            if child:
                self.analyze(child)

    # ── declarations ────────────────────────────────────────────

    def visit_var_decl(self, node):
        type_node = node.children[0]
        name_node = node.children[1]
        var_name = name_node.value
        var_type = type_node.value

        if var_name in self.symbols:
            self.errors.append(f"Variable '{var_name}' already declared")
        else:
            self.symbols[var_name] = var_type

        if len(node.children) == 3:
            init_type = self._get_expr_type(node.children[2])
            if init_type and not self._is_assignable(var_type, init_type):
                self.errors.append(
                    f"Cannot initialise '{var_name}' ({var_type}) with {init_type}"
                )

    # ── assignment ──────────────────────────────────────────────

    def visit_assign(self, node):
        var_name = node.children[0].value
        if var_name not in self.symbols:
            self.errors.append(f"Variable '{var_name}' used before declaration")
            self._get_expr_type(node.children[1])
            return
        lhs_type = self.symbols[var_name]
        rhs_type = self._get_expr_type(node.children[1])
        if rhs_type and not self._is_assignable(lhs_type, rhs_type):
            self.errors.append(
                f"Cannot assign {rhs_type} to '{var_name}' ({lhs_type})"
            )

    # ── identifier use ──────────────────────────────────────────

    def visit_id(self, node):
        if node.value not in self.symbols:
            self.warnings.append(f"Variable '{node.value}' may be undeclared")
        return self.symbols.get(node.value)

    # ── control flow ────────────────────────────────────────────

    def visit_if_stmt(self, node):
        self._get_expr_type(node.children[0])
        self.analyze(node.children[1])
        if len(node.children) == 3:
            self.analyze(node.children[2])

    def visit_while(self, node):
        self._get_expr_type(node.children[0])
        self.analyze(node.children[1])

    def visit_for(self, node):
        if node.children[0]:
            self.analyze(node.children[0])
        if node.children[1]:
            self._get_expr_type(node.children[1])
        if node.children[2]:
            self.analyze(node.children[2])
        if len(node.children) > 3 and node.children[3]:
            self.analyze(node.children[3])

    def visit_do_while(self, node):
        self.analyze(node.children[0])
        self._get_expr_type(node.children[1])

    def visit_return_stmt(self, node):
        if node.children:
            self._get_expr_type(node.children[0])

    def visit_switch(self, node):
        self._get_expr_type(node.children[0])
        for child in node.children[1:]:
            if child:
                self.analyze(child)

    def visit_case(self, node):
        self._get_expr_type(node.children[0])
        if len(node.children) > 1:
            self.analyze(node.children[1])

    def visit_default(self, node):
        if node.children:
            self.analyze(node.children[0])

    # ── expression type inference ───────────────────────────────

    def _get_expr_type(self, node):
        if not node:
            return None
        t = node.type

        if t == 'num':
            return 'int'
        elif t == 'float_num':
            return 'float'
        elif t == 'string':
            return 'string'
        elif t == 'id':
            name = node.value
            if name not in self.symbols:
                self.warnings.append(f"Variable '{name}' may be undeclared")
                return None
            return self.symbols[name]
        elif t == 'func_call':
            # Cannot infer return type without function signatures
            for child in node.children:
                self._get_expr_type(child)
            return None
        elif t == 'comparison':
            self._get_expr_type(node.children[0])
            self._get_expr_type(node.children[1])
            return 'int'
        elif t in ('logic_and', 'logic_or'):
            self._get_expr_type(node.children[0])
            self._get_expr_type(node.children[1])
            return 'int'
        elif t in ('arith_expr', 'term'):
            lt = self._get_expr_type(node.children[0])
            rt = self._get_expr_type(node.children[1])
            op = node.value

            if lt == 'string' or rt == 'string':
                if lt == 'string' and rt == 'string' and op == '+':
                    return 'string'
                self.errors.append(f"Invalid string arithmetic: {lt} {op} {rt}")
                return None

            if lt in ('int', 'float') and rt in ('int', 'float'):
                return 'float' if 'float' in (lt, rt) else 'int'
            return None
        elif t == 'unary_minus':
            return self._get_expr_type(node.children[0])
        elif t == 'unary_not':
            self._get_expr_type(node.children[0])
            return 'int'
        else:
            for child in (node.children or []):
                if child:
                    self._get_expr_type(child)
            return None

    def _is_assignable(self, lhs, rhs):
        if lhs == rhs:
            return True
        if lhs == 'float' and rhs == 'int':
            return True
        if lhs == 'double' and rhs in ('int', 'float'):
            return True
        return False
