#include <fstream>
#include <sstream>

#include "tokenizer.h"
#include "parser.h"
#include "cfg.h"
#include "flowchart.h"

int main(int argc, char** argv) {
    if (argc < 2)
        return 1;

    std::ifstream f(argv[1]);
    if (!f)
        return 1;

    std::stringstream ss;
    ss << f.rdbuf();
    std::string src = ss.str();

    Tokenizer tz(src);
    tz.run();
    auto toks = tz.get();

    Parser p(toks);
    auto ast_nodes = p.parse();

    // Convert vector<unique_ptr<ASTNode>> to AST (alias for vector<unique_ptr<ASTNode>>)
    AST ast;
    for (auto& n : ast_nodes)
        ast.push_back(std::move(n));

    CFGBuilder cb;
    auto cfg = cb.build(ast);

    Flowchart::toDot(cfg, "flowchart.dot");
    return 0;
}
