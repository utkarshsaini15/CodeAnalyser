# parser_module.py — Recursive-descent parser producing an AST
# Handles: variable declarations (int/float/string/char/bool/double/void),
#          assignments, if/else, while, for, do-while, return,
#          switch-case, break, continue, and generic statements (I/O etc.)

from .ast_nodes import ASTNode


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    # ── helpers ──────────────────────────────────────────────────

    def current(self):
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return {'type': 'EOF', 'value': None}

    def peek_next(self):
        if self.pos + 1 < len(self.tokens):
            return self.tokens[self.pos + 1]
        return {'type': 'EOF', 'value': None}

    def eat(self, token_type):
        cur = self.current()
        if cur['type'] == token_type:
            self.pos += 1
            return cur
        raise RuntimeError(
            f"Expected {token_type} but got {cur['type']} ('{cur['value']}')"
        )

    def match(self, token_type):
        if self.current()['type'] == token_type:
            return self.eat(token_type)
        return None

    TYPE_TOKENS = {'INT', 'FLOAT_KW', 'DOUBLE', 'STRING_KW', 'CHAR_KW', 'VOID', 'BOOL_KW'}
    STMT_STARTERS = {'INT', 'FLOAT_KW', 'DOUBLE', 'STRING_KW', 'CHAR_KW', 'VOID',
                     'BOOL_KW', 'ID', 'IF', 'RETURN', 'WHILE', 'FOR', 'DO',
                     'SWITCH', 'BREAK', 'CONTINUE'}

    # ── entry point ─────────────────────────────────────────────

    def parse(self):
        node = ASTNode('program')
        # Skip preprocessor directives at the top
        while self.current()['type'] == 'PREPROCESSOR':
            self.pos += 1
        # Skip 'using namespace std;' and similar
        while self.current()['type'] == 'ID' and self.current()['value'] == 'using':
            while self.current()['type'] != 'SEMI' and self.current()['type'] != 'EOF':
                self.pos += 1
            if self.current()['type'] == 'SEMI':
                self.pos += 1

        # Try to parse function definitions
        while self.current()['type'] != 'EOF':
            if self.current()['type'] in self.TYPE_TOKENS:
                next_tok = self.peek_next()
                if next_tok['type'] == 'MAIN':
                    node.add_child(self.function())
                elif next_tok['type'] == 'ID':
                    # Could be a function or a global variable
                    # Peek further to check for '('
                    saved = self.pos
                    self.pos += 2  # skip type and name
                    if self.current()['type'] == 'LPAREN':
                        self.pos = saved
                        node.add_child(self.named_function())
                    else:
                        self.pos = saved
                        # global variable — skip it
                        while self.current()['type'] != 'SEMI' and self.current()['type'] != 'EOF':
                            self.pos += 1
                        self.match('SEMI')
                else:
                    self.pos += 1
            else:
                self.pos += 1  # skip unrecognised top-level tokens

        return node

    # ── function ────────────────────────────────────────────────

    def function(self):
        node = ASTNode('function')
        node.add_child(self.type_spec())
        main_tok = self.eat('MAIN')
        node.add_child(ASTNode('main', main_tok['value']))
        self.eat('LPAREN')
        self.eat('RPAREN')
        node.add_child(self.compound_stmt())
        return node

    def named_function(self):
        node = ASTNode('function')
        node.add_child(self.type_spec())
        name_tok = self.eat('ID')
        node.add_child(ASTNode('func_name', name_tok['value']))
        self.eat('LPAREN')
        # skip parameters for now
        while self.current()['type'] != 'RPAREN' and self.current()['type'] != 'EOF':
            self.pos += 1
        self.eat('RPAREN')
        node.add_child(self.compound_stmt())
        return node

    def type_spec(self):
        cur = self.current()
        if cur['type'] in self.TYPE_TOKENS:
            self.pos += 1
            return ASTNode('type', cur['value'])
        raise RuntimeError(f"Expected type specifier, got {cur['type']}")

    # ── compound statement ──────────────────────────────────────

    def compound_stmt(self):
        node = ASTNode('compound_stmt')
        self.eat('LBRACE')
        while self.current()['type'] != 'RBRACE' and self.current()['type'] != 'EOF':
            if self.current()['type'] in self.STMT_STARTERS:
                node.add_child(self.stmt())
            else:
                # Skip unexpected tokens to avoid infinite loop
                self.pos += 1
        self.eat('RBRACE')
        return node

    # ── statement ───────────────────────────────────────────────

    def stmt(self):
        tok = self.current()

        if tok['type'] in self.TYPE_TOKENS:
            return self.var_decl()

        elif tok['type'] == 'ID':
            next_tok = self.peek_next()
            if next_tok['type'] == 'OP' and next_tok['value'] == '=':
                return self.assign_stmt()
            elif next_tok['type'] == 'OP' and next_tok['value'] in ('++', '--'):
                return self.inc_dec_stmt()
            else:
                return self.generic_stmt()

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

        elif tok['type'] == 'SWITCH':
            return self.switch_stmt()

        elif tok['type'] == 'BREAK':
            self.eat('BREAK')
            self.eat('SEMI')
            return ASTNode('break')

        elif tok['type'] == 'CONTINUE':
            self.eat('CONTINUE')
            self.eat('SEMI')
            return ASTNode('continue')

        else:
            return self.generic_stmt()

    # ── variable declaration ────────────────────────────────────

    def var_decl(self):
        """Handle: int x;  int x = 5;  int a, b = 5;  int a = 1, b, c = 3;"""
        type_node = self.type_spec()
        nodes = []

        # First variable
        node = ASTNode('var_decl')
        node.add_child(ASTNode('type', type_node.value))
        id_tok = self.eat('ID')
        node.add_child(ASTNode('id', id_tok['value']))
        if self.current()['type'] == 'OP' and self.current()['value'] == '=':
            self.eat('OP')
            node.add_child(self.expr())
        nodes.append(node)

        # Additional comma-separated variables
        while self.current()['type'] == 'COMMA':
            self.eat('COMMA')
            extra = ASTNode('var_decl')
            extra.add_child(ASTNode('type', type_node.value))
            id_tok2 = self.eat('ID')
            extra.add_child(ASTNode('id', id_tok2['value']))
            if self.current()['type'] == 'OP' and self.current()['value'] == '=':
                self.eat('OP')
                extra.add_child(self.expr())
            nodes.append(extra)

        self.eat('SEMI')

        if len(nodes) == 1:
            return nodes[0]

        # Wrap multiple declarations in a compound node
        wrapper = ASTNode('compound_stmt')
        for n in nodes:
            wrapper.add_child(n)
        return wrapper

    # ── assignment ──────────────────────────────────────────────

    def assign_stmt(self):
        node = ASTNode('assign')
        id_tok = self.eat('ID')
        node.add_child(ASTNode('id', id_tok['value']))
        self.eat('OP')  # '='
        node.add_child(self.expr())
        self.eat('SEMI')
        return node

    # ── increment / decrement ───────────────────────────────────

    def inc_dec_stmt(self):
        id_tok = self.eat('ID')
        op_tok = self.eat('OP')
        self.eat('SEMI')
        return ASTNode('stmt', f"{id_tok['value']}{op_tok['value']}")

    # ── generic statement (I/O, function calls, etc.) ───────────

    def generic_stmt(self):
        text_tokens = []
        while self.current()['type'] not in ('SEMI', 'EOF', 'RBRACE'):
            text_tokens.append(self.current()['value'])
            self.pos += 1
        if self.current()['type'] == 'SEMI':
            text_tokens.append(self.eat('SEMI')['value'])
        raw_text = " ".join(text_tokens).strip()
        return ASTNode('stmt', raw_text)

    # ── if / else ───────────────────────────────────────────────

    def if_stmt(self):
        node = ASTNode('if_stmt')
        self.eat('IF')
        self.eat('LPAREN')
        node.add_child(self.expr())
        self.eat('RPAREN')

        if self.current()['type'] == 'LBRACE':
            node.add_child(self.compound_stmt())
        else:
            node.add_child(self.stmt())

        if self.current()['type'] == 'ELSE':
            self.eat('ELSE')
            if self.current()['type'] == 'LBRACE':
                node.add_child(self.compound_stmt())
            elif self.current()['type'] == 'IF':
                node.add_child(self.if_stmt())
            else:
                node.add_child(self.stmt())

        return node

    # ── while ───────────────────────────────────────────────────

    def while_stmt(self):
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

    # ── for ─────────────────────────────────────────────────────

    def for_stmt(self):
        node = ASTNode('for')
        self.eat('FOR')
        self.eat('LPAREN')

        # init clause
        if self.current()['type'] in self.TYPE_TOKENS:
            node.add_child(self.var_decl())
        elif self.current()['type'] == 'ID':
            node.add_child(self.assign_stmt())
        else:
            node.add_child(None)
            self.eat('SEMI')

        # condition clause
        if self.current()['type'] != 'SEMI':
            node.add_child(self.expr())
            self.eat('SEMI')
        else:
            node.add_child(None)
            self.eat('SEMI')

        # update clause (no semicolon)
        if self.current()['type'] == 'ID':
            nxt = self.peek_next()
            if nxt['type'] == 'OP' and nxt['value'] in ('++', '--'):
                id_tok = self.eat('ID')
                op_tok = self.eat('OP')
                node.add_child(ASTNode('stmt', f"{id_tok['value']}{op_tok['value']}"))
            elif nxt['type'] == 'OP' and nxt['value'] == '=':
                node.add_child(self.assign_expr())
            else:
                node.add_child(None)
        else:
            node.add_child(None)

        self.eat('RPAREN')

        if self.current()['type'] == 'LBRACE':
            node.add_child(self.compound_stmt())
        else:
            node.add_child(self.stmt())

        return node

    # ── do-while ────────────────────────────────────────────────

    def do_while_stmt(self):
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

    # ── switch-case ─────────────────────────────────────────────

    def switch_stmt(self):
        node = ASTNode('switch')
        self.eat('SWITCH')
        self.eat('LPAREN')
        node.add_child(self.expr())
        self.eat('RPAREN')
        self.eat('LBRACE')

        while self.current()['type'] in ('CASE', 'DEFAULT'):
            if self.current()['type'] == 'CASE':
                case_node = ASTNode('case')
                self.eat('CASE')
                case_node.add_child(self.expr())
                self.eat('COLON')
                body = ASTNode('compound_stmt')
                while self.current()['type'] in self.STMT_STARTERS:
                    body.add_child(self.stmt())
                case_node.add_child(body)
                node.add_child(case_node)
            else:
                default_node = ASTNode('default')
                self.eat('DEFAULT')
                self.eat('COLON')
                body = ASTNode('compound_stmt')
                while self.current()['type'] in self.STMT_STARTERS:
                    body.add_child(self.stmt())
                default_node.add_child(body)
                node.add_child(default_node)

        self.eat('RBRACE')
        return node

    # ── return ──────────────────────────────────────────────────

    def return_stmt(self):
        node = ASTNode('return_stmt')
        self.eat('RETURN')
        if self.current()['type'] != 'SEMI':
            node.add_child(self.expr())
        else:
            node.add_child(ASTNode('num', '0'))
        self.eat('SEMI')
        return node

    # ── bare assignment expression (for-loop update) ────────────

    def assign_expr(self):
        node = ASTNode('assign')
        id_tok = self.eat('ID')
        node.add_child(ASTNode('id', id_tok['value']))
        self.eat('OP')  # '='
        node.add_child(self.expr())
        return node

    # ── expressions ─────────────────────────────────────────────

    def expr(self):
        """expr → logic_or"""
        return self.logic_or()

    def logic_or(self):
        node = self.logic_and()
        while self.current()['type'] == 'OP' and self.current()['value'] == '||':
            op = self.eat('OP')
            right = self.logic_and()
            new_node = ASTNode('logic_or', op['value'])
            new_node.add_child(node)
            new_node.add_child(right)
            node = new_node
        return node

    def logic_and(self):
        node = self.comparison()
        while self.current()['type'] == 'OP' and self.current()['value'] == '&&':
            op = self.eat('OP')
            right = self.comparison()
            new_node = ASTNode('logic_and', op['value'])
            new_node.add_child(node)
            new_node.add_child(right)
            node = new_node
        return node

    def comparison(self):
        node = self.arith_expr()
        if self.current()['type'] == 'OP' and self.current()['value'] in ('<', '>', '==', '!=', '<=', '>='):
            op = self.eat('OP')
            right = self.arith_expr()
            new_node = ASTNode('comparison', op['value'])
            new_node.add_child(node)
            new_node.add_child(right)
            return new_node
        return node

    def arith_expr(self):
        node = self.term()
        while self.current()['type'] == 'OP' and self.current()['value'] in ('+', '-'):
            op = self.eat('OP')
            right = self.term()
            new_node = ASTNode('arith_expr', op['value'])
            new_node.add_child(node)
            new_node.add_child(right)
            node = new_node
        return node

    def term(self):
        node = self.factor()
        while self.current()['type'] == 'OP' and self.current()['value'] in ('*', '/', '%'):
            op = self.eat('OP')
            right = self.factor()
            new_node = ASTNode('term', op['value'])
            new_node.add_child(node)
            new_node.add_child(right)
            node = new_node
        return node

    def factor(self):
        tok = self.current()

        if tok['type'] == 'NUM':
            self.eat('NUM')
            return ASTNode('num', tok['value'])

        elif tok['type'] == 'FLOAT_NUM':
            self.eat('FLOAT_NUM')
            return ASTNode('float_num', tok['value'])

        elif tok['type'] == 'STRING':
            self.eat('STRING')
            return ASTNode('string', tok['value'])

        elif tok['type'] == 'CHAR_LIT':
            self.eat('CHAR_LIT')
            return ASTNode('string', tok['value'])

        elif tok['type'] in ('TRUE', 'FALSE'):
            val = self.eat(tok['type'])
            return ASTNode('num', val['value'])

        elif tok['type'] == 'ID':
            self.eat('ID')
            # Check for function call: id(...)
            if self.current()['type'] == 'LPAREN':
                self.eat('LPAREN')
                args = []
                while self.current()['type'] != 'RPAREN' and self.current()['type'] != 'EOF':
                    args.append(self.expr())
                    if self.current()['type'] == 'COMMA':
                        self.eat('COMMA')
                self.eat('RPAREN')
                call = ASTNode('func_call', tok['value'])
                for a in args:
                    call.add_child(a)
                return call
            return ASTNode('id', tok['value'])

        elif tok['type'] == 'LPAREN':
            self.eat('LPAREN')
            node = self.expr()
            self.eat('RPAREN')
            return node

        elif tok['type'] == 'OP' and tok['value'] == '-':
            self.eat('OP')
            operand = self.factor()
            neg = ASTNode('unary_minus', '-')
            neg.add_child(operand)
            return neg

        elif tok['type'] == 'OP' and tok['value'] == '!':
            self.eat('OP')
            operand = self.factor()
            neg = ASTNode('unary_not', '!')
            neg.add_child(operand)
            return neg

        else:
            # Fallback — consume and wrap as raw text
            self.pos += 1
            return ASTNode('id', tok['value'])
