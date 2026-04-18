#ifndef FLOWCHART_H
#define FLOWCHART_H

#include "cfg.h"
#include <string>

class Flowchart {
public:
    static void toDot(const CFG&, const std::string&);
};

#endif
