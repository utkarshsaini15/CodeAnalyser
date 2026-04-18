# tac.py — Three-Address Code generator
# Walks the AST and emits TAC with temporary variables (t1, t2, …) and labels (L1, L2, …).

from .ast_nodes import ASTNode


class TACGenerator:
    def __init__(self):
        self.temp_count = 0
        self.label_count = 0
        self.code = []

    def new_temp(self):
        self.temp_count += 1
        return f't{self.temp_count}'

    def new_label(self):
        self.label_count += 1
        return f'L{self.label_count}'

    def generate(self, ast_root):
        self.code.clear()
        self.temp_count = 0
        self.label_count = 0
        self._emit('# ──── three-address code ────')

        func = ast_root.children[0] if ast_root.children else ast_root
        self._process(func)
        return self.code

    def _emit(self, line):
        self.code.append(line)

    def _process(self, node):
        t = node.type

        # Containers
        if t in ('program', 'function', 'compound_stmt'):
            for c in (node.children or []):
                if c:
                    self._process(c)

        elif t == 'var_decl':
            vtype = node.children[0].value
            vname = node.children[1].value
            if len(node.children) == 3:
                tmp = self._process(node.children[2])
                self._emit(f'{vname} = {tmp}')
            else:
                self._emit(f'# declare {vtype} {vname}')

        elif t == 'assign':
            vname = node.children[0].value
            tmp = self._process(node.children[1])
            self._emit(f'{vname} = {tmp}')

        elif t == 'return_stmt':
            if node.children:
                tmp = self._process(node.children[0])
                self._emit(f'return {tmp}')
            else:
                self._emit('return')

        elif t == 'stmt':
            raw = (node.value or '').strip()
            self._emit(f'# {raw}')

        elif t == 'break':
            self._emit('# break')

        elif t == 'continue':
            self._emit('# continue')

        # ── if ──────────────────────────────────────────────────
        elif t == 'if_stmt':
            cond_tmp = self._process(node.children[0])
            lt = self.new_label()
            lf = self.new_label()
            le = self.new_label()

            self._emit(f'if {cond_tmp} goto {lt}')
            self._emit(f'goto {lf}')

            self._emit(f'{lt}:')
            self._process(node.children[1])
            self._emit(f'goto {le}')

            self._emit(f'{lf}:')
            if len(node.children) == 3:
                self._process(node.children[2])
            self._emit(f'{le}:')

        # ── while ───────────────────────────────────────────────
        elif t == 'while':
            ls = self.new_label()
            lb = self.new_label()
            le = self.new_label()

            self._emit(f'{ls}:')
            cond_tmp = self._process(node.children[0])
            self._emit(f'if {cond_tmp} goto {lb}')
            self._emit(f'goto {le}')

            self._emit(f'{lb}:')
            self._process(node.children[1])
            self._emit(f'goto {ls}')
            self._emit(f'{le}:')

        # ── for ─────────────────────────────────────────────────
        elif t == 'for':
            if node.children[0]:
                self._process(node.children[0])

            ls = self.new_label()
            lb = self.new_label()
            le = self.new_label()

            self._emit(f'{ls}:')
            if node.children[1]:
                cond_tmp = self._process(node.children[1])
                self._emit(f'if {cond_tmp} goto {lb}')
                self._emit(f'goto {le}')
            else:
                self._emit(f'goto {lb}')

            self._emit(f'{lb}:')
            self._process(node.children[3])
            if node.children[2]:
                self._process(node.children[2])
            self._emit(f'goto {ls}')
            self._emit(f'{le}:')

        # ── do-while ────────────────────────────────────────────
        elif t == 'do_while':
            lb = self.new_label()
            le = self.new_label()

            self._emit(f'{lb}:')
            self._process(node.children[0])
            cond_tmp = self._process(node.children[1])
            self._emit(f'if {cond_tmp} goto {lb}')
            self._emit(f'{le}:')

        # ── switch ──────────────────────────────────────────────
        elif t == 'switch':
            expr_tmp = self._process(node.children[0])
            le = self.new_label()
            for child in node.children[1:]:
                if not child:
                    continue
                if child.type == 'case':
                    case_tmp = self._process(child.children[0])
                    lc = self.new_label()
                    ln = self.new_label()
                    cmp = self.new_temp()
                    self._emit(f'{cmp} = {expr_tmp} == {case_tmp}')
                    self._emit(f'if {cmp} goto {lc}')
                    self._emit(f'goto {ln}')
                    self._emit(f'{lc}:')
                    if len(child.children) > 1:
                        self._process(child.children[1])
                    self._emit(f'goto {le}')
                    self._emit(f'{ln}:')
                elif child.type == 'default':
                    if child.children:
                        self._process(child.children[0])
            self._emit(f'{le}:')

        # ── expressions ─────────────────────────────────────────
        elif t == 'comparison':
            l = self._process(node.children[0])
            r = self._process(node.children[1])
            tmp = self.new_temp()
            self._emit(f'{tmp} = {l} {node.value} {r}')
            return tmp

        elif t in ('arith_expr', 'term'):
            l = self._process(node.children[0])
            r = self._process(node.children[1])
            tmp = self.new_temp()
            self._emit(f'{tmp} = {l} {node.value} {r}')
            return tmp

        elif t in ('logic_and', 'logic_or'):
            l = self._process(node.children[0])
            r = self._process(node.children[1])
            tmp = self.new_temp()
            self._emit(f'{tmp} = {l} {node.value} {r}')
            return tmp

        elif t == 'unary_minus':
            inner = self._process(node.children[0])
            tmp = self.new_temp()
            self._emit(f'{tmp} = -{inner}')
            return tmp

        elif t == 'unary_not':
            inner = self._process(node.children[0])
            tmp = self.new_temp()
            self._emit(f'{tmp} = !{inner}')
            return tmp

        elif t == 'func_call':
            args = []
            for c in node.children:
                args.append(self._process(c))
            tmp = self.new_temp()
            self._emit(f'{tmp} = call {node.value}({", ".join(str(a) for a in args)})')
            return tmp

        elif t == 'num':
            return node.value
        elif t == 'float_num':
            return node.value
        elif t == 'id':
            return node.value
        elif t == 'string':
            return node.value

        else:
            for c in (node.children or []):
                if c:
                    self._process(c)
        return None
