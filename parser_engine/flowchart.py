# flowchart.py — Generate Mermaid.js flowchart syntax from AST
# Produces an interactive, colour-coded diagram rendered in the browser.

from .ast_nodes import ASTNode


class MermaidFlowchartGenerator:
    """Walk the AST and build a Mermaid flowchart definition string."""

    def __init__(self):
        self.node_count = 0
        self.nodes = []          # mermaid node definition lines
        self.edges = []          # mermaid edge definition lines
        self.node_classes = {}   # nid → css class name
        self.node_data = {}      # nid → {label, code, type}
        self.last_node = None

    # ── helpers ─────────────────────────────────────────────────

    def _new_id(self):
        self.node_count += 1
        return f'n{self.node_count}'

    @staticmethod
    def _escape(text):
        """Escape characters that break Mermaid label syntax."""
        text = str(text)
        text = text.replace('"', "'")
        text = text.replace('#', "⌗")
        text = text.replace('&', " and ")
        text = text.replace('<', "‹")
        text = text.replace('>', "›")
        text = text.replace('%', " mod ")
        text = text.replace('{', "(")
        text = text.replace('}', ")")
        text = text.replace('|', "¦")
        return text

    def _add_node(self, nid, label, shape='rect', cls='process'):
        safe = self._escape(label)
        if shape == 'stadium':
            self.nodes.append(f'    {nid}(["{safe}"])')
        elif shape == 'diamond':
            self.nodes.append(f'    {nid}' + '{' + f'"{safe}"' + '}')
        elif shape == 'parallelogram':
            self.nodes.append(f'    {nid}[/"{safe}"/]')
        elif shape == 'hex':
            self.nodes.append(f'    {nid}' + '{{' + f'"{safe}"' + '}}')
        elif shape == 'circle':
            self.nodes.append(f'    {nid}((" "))')
        elif shape == 'subroutine':
            self.nodes.append(f'    {nid}[["{safe}"]]')
        else:
            self.nodes.append(f'    {nid}["{safe}"]')
        self.node_classes[nid] = cls
        self.node_data[nid] = {'label': label, 'cls': cls}

    def _add_edge(self, src, dst, label=None):
        if label:
            self.edges.append(f'    {src} -->|"{label}"| {dst}')
        else:
            self.edges.append(f'    {src} --> {dst}')

    @staticmethod
    def _is_io(text):
        text_lower = text.lower()
        return any(kw in text_lower for kw in
                   ['cin', 'cout', 'scanf', 'printf', 'getline',
                    'puts', 'gets', 'print', 'input', 'read', 'write'])

    # ── expression → string ─────────────────────────────────────

    def _expr_str(self, node):
        if not node:
            return ''
        t = node.type
        if t in ('num', 'float_num', 'string', 'id'):
            return str(node.value)
        if t in ('comparison', 'arith_expr', 'term', 'logic_and', 'logic_or'):
            left = self._expr_str(node.children[0])
            right = self._expr_str(node.children[1])
            return f'{left} {node.value} {right}'
        if t == 'unary_minus':
            return f'-{self._expr_str(node.children[0])}'
        if t == 'unary_not':
            return f'!{self._expr_str(node.children[0])}'
        if t == 'func_call':
            args = ', '.join(self._expr_str(c) for c in node.children)
            return f'{node.value}({args})'
        return str(node.value or node.type)

    # ── node label formatter ─────────────────────────────────────

    def _label(self, node):
        t = node.type
        if t == 'var_decl':
            vt = node.children[0].value
            vn = node.children[1].value
            if len(node.children) == 3:
                return f'{vt} {vn} = {self._expr_str(node.children[2])}'
            return f'{vt} {vn}'
        if t == 'assign':
            return f'{node.children[0].value} = {self._expr_str(node.children[1])}'
        if t == 'return_stmt':
            return f'return {self._expr_str(node.children[0])}'
        if t == 'stmt':
            return node.value
        if t == 'break':
            return 'break'
        if t == 'continue':
            return 'continue'
        return str(node.value or node.type)

    # ── public API ──────────────────────────────────────────────

    def generate(self, ast):
        """Return (mermaid_str, node_data_dict)."""
        start = self._new_id()
        self._add_node(start, 'Start', 'stadium', 'startEnd')
        self.last_node = start

        self._walk(ast)

        end = self._new_id()
        self._add_node(end, 'End', 'stadium', 'startEnd')
        if self.last_node:
            self._add_edge(self.last_node, end)

        return self._build(), self.node_data

    # ── build final mermaid text ────────────────────────────────

    def _build(self):
        lines = ['flowchart TD']
        lines.extend(self.nodes)
        lines.append('')
        lines.extend(self.edges)
        lines.append('')
        # Class definitions — colour-coded by node purpose
        lines.append('    classDef startEnd fill:#10b981,stroke:#059669,color:#fff,stroke-width:2px,font-weight:bold')
        lines.append('    classDef process fill:#3b82f6,stroke:#2563eb,color:#fff,stroke-width:2px')
        lines.append('    classDef decision fill:#f59e0b,stroke:#d97706,color:#000,stroke-width:2px,font-weight:bold')
        lines.append('    classDef io fill:#8b5cf6,stroke:#7c3aed,color:#fff,stroke-width:2px')
        lines.append('    classDef returnNode fill:#ef4444,stroke:#dc2626,color:#fff,stroke-width:2px')
        lines.append('    classDef merge fill:#475569,stroke:#334155,color:#94a3b8,stroke-width:1px')
        lines.append('    classDef switchNode fill:#ec4899,stroke:#db2777,color:#fff,stroke-width:2px')

        # Apply classes
        for nid, cls in self.node_classes.items():
            lines.append(f'    class {nid} {cls}')

        return '\n'.join(lines)

    # ── recursive AST walk ──────────────────────────────────────

    def _walk(self, node):
        t = node.type

        # Containers — recurse
        if t in ('program', 'function', 'compound_stmt'):
            for child in (node.children or []):
                if child and child.type not in ('type', 'main', 'func_name'):
                    self._walk(child)

        # Simple statements → box (or parallelogram for I/O)
        elif t in ('var_decl', 'assign', 'return_stmt', 'stmt', 'break', 'continue'):
            label = self._label(node)
            is_io = self._is_io(label) if t == 'stmt' else False
            shape = 'parallelogram' if is_io else 'rect'
            cls = 'io' if is_io else ('returnNode' if t == 'return_stmt' else 'process')
            nid = self._new_id()
            self._add_node(nid, label, shape, cls)
            if self.last_node:
                self._add_edge(self.last_node, nid)
            self.last_node = nid

        # ── if-else ─────────────────────────────────────────────
        elif t == 'if_stmt':
            cond_label = self._expr_str(node.children[0])
            diamond = self._new_id()
            self._add_node(diamond, cond_label, 'diamond', 'decision')
            if self.last_node:
                self._add_edge(self.last_node, diamond)

            # Then branch
            before_then = self.node_count
            self.last_node = None
            self._walk(node.children[1])
            then_end = self.last_node

            if self.node_count > before_then:
                then_entry = f'n{before_then + 1}'
                self._add_edge(diamond, then_entry, 'Yes')
            else:
                then_end = diamond

            # Else branch
            if len(node.children) == 3:
                before_else = self.node_count
                self.last_node = None
                self._walk(node.children[2])
                else_end = self.last_node

                if self.node_count > before_else:
                    else_entry = f'n{before_else + 1}'
                    self._add_edge(diamond, else_entry, 'No')
                else:
                    else_end = diamond

                merge = self._new_id()
                self._add_node(merge, ' ', 'circle', 'merge')
                if then_end and then_end != diamond:
                    self._add_edge(then_end, merge)
                if else_end and else_end != diamond:
                    self._add_edge(else_end, merge)
                # If both branches were empty, connect diamond directly
                if then_end == diamond and else_end == diamond:
                    self._add_edge(diamond, merge)
                self.last_node = merge
            else:
                merge = self._new_id()
                self._add_node(merge, ' ', 'circle', 'merge')
                if then_end and then_end != diamond:
                    self._add_edge(then_end, merge)
                self._add_edge(diamond, merge, 'No')
                self.last_node = merge

        # ── while loop ──────────────────────────────────────────
        elif t == 'while':
            cond_label = self._expr_str(node.children[0])
            cond_id = self._new_id()
            self._add_node(cond_id, cond_label, 'diamond', 'decision')
            if self.last_node:
                self._add_edge(self.last_node, cond_id)

            before = self.node_count
            self.last_node = None
            self._walk(node.children[1])
            body_end = self.last_node

            if self.node_count > before:
                self._add_edge(cond_id, f'n{before + 1}', 'Yes')
                if body_end:
                    self._add_edge(body_end, cond_id)

            merge = self._new_id()
            self._add_node(merge, ' ', 'circle', 'merge')
            self._add_edge(cond_id, merge, 'No')
            self.last_node = merge

        # ── for loop ────────────────────────────────────────────
        elif t == 'for':
            # Init
            if node.children[0]:
                self._walk(node.children[0])

            cond_label = self._expr_str(node.children[1]) if node.children[1] else 'true'
            cond_id = self._new_id()
            self._add_node(cond_id, f'for: {cond_label}', 'diamond', 'decision')
            if self.last_node:
                self._add_edge(self.last_node, cond_id)

            # Body
            before = self.node_count
            self.last_node = None
            self._walk(node.children[3])
            body_end = self.last_node

            if self.node_count > before:
                self._add_edge(cond_id, f'n{before + 1}', 'Yes')

            # Update
            upd = node.children[2]
            if upd:
                upd_id = self._new_id()
                upd_label = self._label(upd) if upd.type in ('assign', 'stmt') else self._expr_str(upd)
                self._add_node(upd_id, upd_label, 'rect', 'process')
                if body_end:
                    self._add_edge(body_end, upd_id)
                self._add_edge(upd_id, cond_id)
            else:
                if body_end:
                    self._add_edge(body_end, cond_id)

            merge = self._new_id()
            self._add_node(merge, ' ', 'circle', 'merge')
            self._add_edge(cond_id, merge, 'No')
            self.last_node = merge

        # ── do-while ────────────────────────────────────────────
        elif t == 'do_while':
            before = self.node_count
            self._walk(node.children[0])
            body_end = self.last_node
            body_entry = f'n{before + 1}'

            cond_label = self._expr_str(node.children[1])
            cond_id = self._new_id()
            self._add_node(cond_id, f'while ({cond_label})', 'diamond', 'decision')
            if body_end:
                self._add_edge(body_end, cond_id)
            self._add_edge(cond_id, body_entry, 'Yes')

            merge = self._new_id()
            self._add_node(merge, ' ', 'circle', 'merge')
            self._add_edge(cond_id, merge, 'No')
            self.last_node = merge

        # ── switch-case ─────────────────────────────────────────
        elif t == 'switch':
            expr_label = self._expr_str(node.children[0])
            switch_id = self._new_id()
            self._add_node(switch_id, f'switch ({expr_label})', 'hex', 'switchNode')
            if self.last_node:
                self._add_edge(self.last_node, switch_id)

            merge = self._new_id()
            case_children = node.children[1:]
            for child in case_children:
                if not child:
                    continue
                if child.type == 'case':
                    case_label = self._expr_str(child.children[0])
                    before = self.node_count
                    self.last_node = None
                    if len(child.children) > 1:
                        self._walk(child.children[1])
                    case_end = self.last_node
                    if self.node_count > before:
                        self._add_edge(switch_id, f'n{before + 1}', f'case {case_label}')
                        if case_end:
                            self._add_edge(case_end, merge)
                elif child.type == 'default':
                    before = self.node_count
                    self.last_node = None
                    if child.children:
                        self._walk(child.children[0])
                    def_end = self.last_node
                    if self.node_count > before:
                        self._add_edge(switch_id, f'n{before + 1}', 'default')
                        if def_end:
                            self._add_edge(def_end, merge)

            self._add_node(merge, ' ', 'circle', 'merge')
            self.last_node = merge

        # ── other (skip silently) ───────────────────────────────
        else:
            for child in (node.children or []):
                if child:
                    self._walk(child)
