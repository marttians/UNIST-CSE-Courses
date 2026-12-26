#include <iostream>
#include <string>
#include "graph.h"
#include "disjoint_set.h"
#include "mst.h"

using namespace std;

int main() {
    // =========================================
    // Task 1: Test Graph Implementation
    // =========================================
    cout << "===== Task 1: Graph Test =====\n";
    Graph g;
    g.insert_vertex("A");
    g.insert_vertex("B");
    g.insert_vertex("C");
    g.insert_vertex("D");
    g.insert_edge("A", "B", 4);
    g.insert_edge("A", "C", 2);
    g.insert_edge("B", "C", 1);
    g.insert_edge("B", "D", 5);

    cout << "[Original Graph]\n";
    g.print_graph();
    cout << "Vertices: " << g.get_num_vertices()
         << ", Edges: "  << g.get_num_edges() << "\n\n";

    g.remove_edge("A", "B");
    cout << "[After remove_edge(A,B)]\n";
    g.print_graph();
    cout << "\n";
    // =========================================
    // Task 2: Test DisjointSet (Union–Find) 
    // =========================================
    cout << "===== Task 2: DisjointSet Test =====\n";
    DisjointSet uf;
    uf.make_set("A");
    uf.make_set("B");
    uf.make_set("C");
    uf.make_set("D");

    cout << "[Initial sets]\n";
    cout << "contains(A)=" << (uf.contains("A") ? "true" : "false") << "\n";
    cout << "contains(E)=" << (uf.contains("E") ? "true" : "false") << "\n";

    // union operations
    uf.union_sets("A","B");
 
    uf.union_sets("C","D");


    SimpleList* rootA = uf.find("A");
    SimpleList* rootB = uf.find("B");
    cout << "find(A) == find(B): " << (rootA == rootB ? "true" : "false") 
         << " (true expected)\n";

    SimpleList* rootC = uf.find("C");
    SimpleList* rootD = uf.find("D");
    cout << "find(C) == find(D): " << (rootC == rootD ? "true" : "false") 
         << " (true expected)\n";


    // connect components
    uf.union_sets("B","C");
    cout << "After union(B,C):\n";
    
    rootA = uf.find("A"); 
    rootD = uf.find("D"); 
    cout << "find(A) == find(D): " << (rootA == rootD ? "true" : "false") 
         << " (true expected)\n\n";
    // =========================================
    // Task 3: Test MST (Kruskal) 
    // =========================================
    cout << "===== Task 3: MST Test (Kruskal) =====\n";
    Graph g_mst;
    g_mst.insert_edge("A","B",4);
    g_mst.insert_edge("A","C",2);
    g_mst.insert_edge("B","C",1);
    g_mst.insert_edge("B","D",5);
    g_mst.insert_edge("C","D",8);
    g_mst.insert_edge("C","E",10);
    g_mst.insert_edge("D","E",2);
    g_mst.insert_edge("D","F",6);
    g_mst.insert_edge("E","F",3);
    cout << "[Input Graph for MST]\n";
    g_mst.print_graph();

    cout << "Vertices: " << g_mst.get_num_vertices()
         << ", Edges: "  << g_mst.get_num_edges() << "\n\n";


    // Kruskal
    cout << "[Kruskal's MST]\n";
    Graph* kruskal_res = MST::kruskal_mst(g_mst);
   // std::cout << kruskal_res->get_num_edges() << " edges in MST.\n";
    kruskal_res->print_graph();
    int kruskal_w = MST::get_total_weight(*kruskal_res);
    cout << "Total Weight (Kruskal): " << kruskal_w << "\n\n";

    delete kruskal_res;

    cout << "\nAll tests finished.\n";
    return 0;
}