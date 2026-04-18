#include "flowchart.h"
#include <fstream>

void Flowchart::toDot(const CFG& cfg, const std::string& path) {
    std::ofstream f(path);
    f << "digraph G {\n";

    for (auto& n : cfg.nodes) {
        f << "  n" << n->id << " [label=\"" << n->label << "\"];\n";
        for (auto nxt : n->next)
            f << "  n" << n->id << " -> n" << nxt->id << ";\n";
    }

    f << "}\n";
    f.close();
}
