#include "cfg.h"
#include <queue>
#include <typeinfo>

CFG CFGBuilder::build(const AST& ast) {
    CFG cfg;
    auto root = std::make_unique<CFGNode>();
    root->id = 0;
    root->label = "start";
    cfg.root = root.get();
    cfg.nodes.push_back(std::move(root));

    int nid = 1;
    std::queue<CFGNode*> q;
    q.push(cfg.root);

    while (!q.empty()) {
        auto cur = q.front();
        q.pop();

        // For each AST node, create a new CFG node and link from cur
        for (auto& node : ast) {
            auto nxt = std::make_unique<CFGNode>();
            nxt->id = nid;
            nxt->label = typeid(*node).name();
            cur->next.push_back(nxt.get());
            cfg.nodes.push_back(std::move(nxt));
            q.push(cur->next.back());
            nid++;
        }
    }

    return cfg;
}
