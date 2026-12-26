/* Write your code here */
#include "mst.h"
#include <iostream>


Graph* MST::kruskal_mst(const Graph& g) {
    Graph* mst = new Graph();
    DisjointSet ds;

    Vertex* current_vertex = g.vertex_list;
    while (current_vertex != nullptr) {
        mst->insert_vertex(current_vertex->name);
        ds.make_set(current_vertex->name);
        current_vertex = current_vertex->next_vertex;
    }

    int edge_count = 0;
    KEdge* edges = new KEdge[1000]; 
    collect_all_edges(g, edges, edge_count);
    sort_edges(edges, edge_count);

   // std::cout << edge_count << std::endl;
    for (int i = 0; i < edge_count; ++i) {
        KEdge& edge = edges[i];
        SimpleList* set_u = ds.find(edge.source);
        SimpleList* set_v = ds.find(edge.destination);
       // std:: cout << "Considering edge: " << edge.source << " -- " << edge.destination << " [weight: " << edge.weight << "]\n";
        if (set_u != set_v) {
           // std::cout << "Adding edge: " << edge.source << " -- " << edge.destination << " [weight: " << edge.weight << "]\n";
            mst->insert_edge(edge.source, edge.destination, edge.weight);
            ds.union_sets(edge.source, edge.destination);
        }
    }

    delete[] edges;
    return mst;
}

int MST::get_total_weight(const Graph& mst) {
    int total_weight = 0;
    Vertex* current_vertex = mst.vertex_list;
    while (current_vertex != nullptr) {
        Edge* current_edge = current_vertex->edge_list;
        while (current_edge != nullptr) {
            if (current_vertex->name < current_edge->destination->name) {
                total_weight += current_edge->weight;
            }
            current_edge = current_edge->next_edge;
        }
        current_vertex = current_vertex->next_vertex;
    }
    return total_weight;
}

void MST::collect_all_edges(const Graph& g, KEdge* edges, int& count) {
    count = 0;
    Vertex* current_vertex = g.vertex_list;
    while (current_vertex != nullptr) {
        Edge* current_edge = current_vertex->edge_list;
        while (current_edge != nullptr) {
            if (current_vertex->name < current_edge->destination->name) {
                edges[count++] = KEdge(current_vertex->name, current_edge->destination->name, current_edge->weight);
            }
            current_edge = current_edge->next_edge;
        }
        current_vertex = current_vertex->next_vertex;
    }
}

void MST::sort_edges(KEdge* edges, int count) {
    quick_sort(edges, 0, count - 1);
}

void MST::quick_sort(KEdge* edges, int low, int high) {
    if (low < high) {
        int pi = partition(edges, low, high);
        quick_sort(edges, low, pi - 1);
        quick_sort(edges, pi + 1, high);
    }
}

int MST::partition(KEdge* edges, int low, int high) {
    // Random pivot selection
    int randomIndex = low + rand() % (high - low + 1);
    std::swap(edges[randomIndex], edges[high]);
    
    int pivot = edges[high].weight;
    int i = low - 1;
    for (int j = low; j < high; ++j) {
        if (edges[j].weight < pivot) {
            i++;
            std::swap(edges[i], edges[j]);
        }
    }
    std::swap(edges[i + 1], edges[high]);
    return i + 1;
}

