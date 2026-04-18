#include "parser.h"

Parser::Parser(const std::vector<Token>& t)
    : toks(t), pos(0) {}

Token Parser::peek() {
    return toks[pos];
}

Token Parser::get() {
    return toks[pos++];
}

bool Parser::match(TokType t) {
    if (peek().type == t) {
        get();
        return true;
    }
    return false;
}

std::vector<std::unique_ptr<ASTNode>> Parser::parse() {
    std::vector<std::unique_ptr<ASTNode>> nodes;
    while (peek().type != TokType::End)
        nodes.push_back(parseStmt());
    return nodes;
}

std::unique_ptr<Stmt> Parser::parseStmt() {
    // if-statement
    if (match(TokType::KwIf)) {
        match(TokType::LParen);
        auto cond = parseExpr();
        match(TokType::RParen);
        auto thenB = parseStmt();
        std::unique_ptr<Stmt> elseB;
        if (match(TokType::KwElse))
            elseB = parseStmt();

        auto node = std::make_unique<IfStmt>();
        node->cond = std::move(cond);
        node->thenB = std::move(thenB);
        node->elseB = std::move(elseB);
        return node;
    }

    // while-statement
    if (match(TokType::KwWhile)) {
        match(TokType::LParen);
        auto cond = parseExpr();
        match(TokType::RParen);
        auto body = parseStmt();
        auto node = std::make_unique<WhileStmt>();
        node->cond = std::move(cond);
        node->body = std::move(body);
        return node;
    }

    // block { ... }
    if (match(TokType::LBrace)) {
        auto blk = parseBlock();
        return blk;
    }

    // assignment: id = expr;
    if (peek().type == TokType::Id) {
        auto id = get().txt;
        match(TokType::Op);
        auto val = parseExpr();
        match(TokType::Semicolon);
        auto node = std::make_unique<AssignStmt>();
        node->name = id;
        node->val = std::move(val);
        return node;
    }

    return nullptr;
}

std::unique_ptr<BlockStmt> Parser::parseBlock() {
    auto blk = std::make_unique<BlockStmt>();
    while (peek().type != TokType::RBrace && peek().type != TokType::End)
        blk->stmts.push_back(parseStmt());
    match(TokType::RBrace);
    return blk;
}

std::unique_ptr<Expr> Parser::parseExpr() {
    std::unique_ptr<Expr> lhs;
    if (peek().type == TokType::Num) {
        lhs = std::make_unique<NumExpr>(NumExpr{ get().txt });
    } else {
        lhs = std::make_unique<VarExpr>(VarExpr{ get().txt });
    }

    if (peek().type == TokType::Op) {
        std::string op = get().txt;
        auto rhs = parseExpr();
        auto node = std::make_unique<BinExpr>();
        node->op = op;
        node->lhs = std::move(lhs);
        node->rhs = std::move(rhs);
        return node;
    }

    return lhs;
}
