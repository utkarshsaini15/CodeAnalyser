# ast_nodes.py — AST Node definition used across the parser pipeline


class ASTNode:
    """
    A generic tree node representing a parsed code construct.
    Each node has a type (e.g. 'if_stmt', 'var_decl'), an optional value,
    and a list of children.
    """

    def __init__(self, nodetype, value=None):
        self.type = nodetype
        self.value = value
        self.children = []

    def add_child(self, node):
        self.children.append(node)

    def to_dict(self):
        """Serialise the AST to a JSON-friendly dict."""
        d = {"type": self.type}
        if self.value is not None:
            d["value"] = self.value
        if self.children:
            d["children"] = [c.to_dict() if c else None for c in self.children]
        return d

    def __repr__(self, level=0):
        indent = "  " * level
        ret = f"{indent}{self.type}"
        if self.value:
            ret += f": {self.value}"
        ret += "\n"
        for child in self.children:
            if child:
                ret += child.__repr__(level + 1)
        return ret
