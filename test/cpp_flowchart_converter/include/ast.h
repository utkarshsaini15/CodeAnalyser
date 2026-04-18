#ifndef AST_H
#define AST_H

#include <string>
#include <vector>
#include <memory>

struct ASTNode {
    virtual ~ASTNode() = default;
};
using AST = std::vector<std::unique_ptr<ASTNode>>;

struct Stmt : ASTNode {};
struct Expr : ASTNode {};

struct IfStmt : Stmt {
    std::unique_ptr<Expr> cond;
    std::unique_ptr<Stmt> thenB;
    std::unique_ptr<Stmt> elseB;
};

struct WhileStmt : Stmt {
    std::unique_ptr<Expr> cond;
    std::unique_ptr<Stmt> body;
};

struct BlockStmt : Stmt {
    std::vector<std::unique_ptr<Stmt>> stmts;
};

struct AssignStmt : Stmt {
    std::string name;
    std::unique_ptr<Expr> val;
};

struct VarExpr : Expr {
    std::string name;
};

struct NumExpr : Expr {
    std::string val;
};

struct BinExpr : Expr {
    std::string op;
    std::unique_ptr<Expr> lhs, rhs;
};

#endif
