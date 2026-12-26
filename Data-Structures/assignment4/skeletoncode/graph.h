#ifndef GRAPH_H
#define GRAPH_H

#include <iostream>
#include <string>

class Edge;

// Vertex: Represents a node in the graph
class Vertex {
public:
    Vertex(const std::string& name);
    std::string name;        // Vertex name
    Edge* edge_list;         // List of edges
    Vertex* next_vertex;     // Next vertex in graph
};

// Edge: Represents a weighted edge in the graph
class Edge {
public:
    Edge(Vertex* destination, int weight);
    Vertex* destination;     // Where this edge points to
    int weight;              // Edge weight
    Edge* next_edge;         // Next edge in list
};

/**
 * Graph: Undirected weighted graph using adjacency list
 * ---------------------------------------------------
 * Your job is to implement the methods in graph.cpp.
 */
class Graph {
public:
    Graph();                 // Constructor
    ~Graph();                // Destructor
    
    // Insert a new vertex.
    // (If a vertex with 'name' already exists, do nothing).
    void insert_vertex(const std::string& name);
    
    // Insert an undirected edge between v and w.
    // (If v == w (self-loop), do nothing).
    // (If v or w do not exist, create them first).
    // (If the edge v-w already exists, do nothing).
    void insert_edge(const std::string& v, const std::string& w, int weight);
    
    // Remove a vertex and all incident edges.
    // (If the vertex does not exist, do nothing).
    void remove_vertex(const std::string& name);
    
    // Remove an edge between v and w.
    // (If v or w do not exist, or the edge doesn't exist, do nothing).
    void remove_edge(const std::string& v, const std::string& w);
    
    // Find a vertex by name.
    // Returns the Vertex* or nullptr if not found.
    Vertex* find_vertex(const std::string& name) const;
    
    // Get the edge list of a vertex (returns head pointer).
    Edge* get_edges(const std::string& v) const;
    
    // Get the total number of vertices.
    int get_num_vertices() const;
    
    // Get the total number of *undirected* edges.
    int get_num_edges() const;
    
    // Print the graph.
    // (Print each undirected edge only once).
    // (To prevent duplicates, only print if source_name < destination_name,
    // ensuring the alphabetically earlier name comes first).
    // (Refer to the format of the example output and main.cpp in the description).
    void print_graph() const;
    
    Vertex* vertex_list;     // Head of vertex list
};

#endif