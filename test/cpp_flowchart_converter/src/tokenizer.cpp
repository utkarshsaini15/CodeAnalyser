#include "tokenizer.h"
#include <cctype>

Tokenizer::Tokenizer(const std::string& s)
    : src(s), pos(0) {}

void Tokenizer::run() {
    while (pos < src.size()) {
        char c = src[pos];
        if (isspace(c)) {
            pos++;
            continue;
        }

        if (isalpha(c)) {
            std::string id;
            while (pos < src.size() && (isalnum(src[pos]) || src[pos] == '_'))
                id.push_back(src[pos++]);

            if (id == "if")
                toks.push_back({TokType::KwIf, id});
            else if (id == "else")
                toks.push_back({TokType::KwElse, id});
            else if (id == "while")
                toks.push_back({TokType::KwWhile, id});
            else
                toks.push_back({TokType::Id, id});

            continue;
        }

        if (isdigit(c)) {
            std::string num;
            while (pos < src.size() && isdigit(src[pos]))
                num.push_back(src[pos++]);
            toks.push_back({TokType::Num, num});
            continue;
        }

        switch (c) {
            case '(':
                toks.push_back({TokType::LParen, "("});
                break;
            case ')':
                toks.push_back({TokType::RParen, ")"});
                break;
            case '{':
                toks.push_back({TokType::LBrace, "{"});
                break;
            case '}':
                toks.push_back({TokType::RBrace, "}"});
                break;
            case ';':
                toks.push_back({TokType::Semicolon, ";"});
                break;
            case '+': case '-': case '*': case '/':
            case '=': case '<': case '>':
                toks.push_back({TokType::Op, std::string(1, c)});
                break;
            default:
                break;
        }
        pos++;
    }
    toks.push_back({TokType::End, ""});
}

const std::vector<Token>& Tokenizer::get() const {
    return toks;
}
