#ifndef CFG_H
#define CFG_H

#include "ast.h"
#include <vector>
#include <memory>

struct CFGNode {
    int id;
    std::string label;
    std::vector<CFGNode*> next;
};

class CFG {
public:
    std::vector<std::unique_ptr<CFGNode>> nodes;
    CFGNode* root;
};

class CFGBuilder {
public:
    CFG build(const AST&);
};

#endif
