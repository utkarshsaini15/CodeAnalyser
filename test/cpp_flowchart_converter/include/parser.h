#ifndef PARSER_H
#define PARSER_H

#include "tokenizer.h"
#include "ast.h"

class Parser {
    const std::vector<Token>& toks;
    size_t pos;

public:
    Parser(const std::vector<Token>&);
    std::vector<std::unique_ptr<ASTNode>> parse();

private:
    std::unique_ptr<Stmt> parseStmt();
    std::unique_ptr<BlockStmt> parseBlock();
    std::unique_ptr<Expr> parseExpr();
    Token peek();
    Token get();
    bool match(TokType);
};

#endif
