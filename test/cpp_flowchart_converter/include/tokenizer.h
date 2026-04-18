#ifndef TOKENIZER_H
#define TOKENIZER_H

#include <string>
#include <vector>

enum class TokType {
    Id,
    Num,
    KwIf,
    KwElse,
    KwWhile,
    LParen,
    RParen,
    LBrace,
    RBrace,
    Semicolon,
    Op,
    End
};

struct Token {
    TokType type;
    std::string txt;
};

class Tokenizer {
    std::string src;
    size_t pos;
    std::vector<Token> toks;

public:
    Tokenizer(const std::string&);
    void run();
    const std::vector<Token>& get() const;
};

#endif
