/* Write your code here */
#include "graph.h"


Vertex::Vertex(const std::string& name) {
    this->name = name;
    this->edge_list = nullptr;
    this->next_vertex = nullptr;
}

Edge::Edge(Vertex* destination, int weight) {
    this->destination = destination;
    this->weight = weight;
    this->next_edge = nullptr;
}

Graph::Graph() {
    vertex_list = nullptr;
}
Graph::~Graph() {
    Vertex* current_vertex = vertex_list;
    while (current_vertex != nullptr) {
        Edge* current_edge = current_vertex->edge_list;
        while (current_edge != nullptr) {
            Edge* temp_edge = current_edge;
            current_edge = current_edge->next_edge;
            delete temp_edge;
        }
        Vertex* temp_vertex = current_vertex;
        current_vertex = current_vertex->next_vertex;
        delete temp_vertex;
    }
}

void Graph::insert_vertex(const std::string& name) {
    if (find_vertex(name) != nullptr) {
        return; // Vertex already exists
    }
    Vertex* new_vertex = new Vertex(name);
    new_vertex->next_vertex = vertex_list;
    vertex_list = new_vertex;
}

void Graph::insert_edge(const std::string& v, const std::string& w, int weight) {
    if (v == w) {
        return; // No self-loops
    }
    Vertex* vertex_v = find_vertex(v);
    if (vertex_v == nullptr) {
        insert_vertex(v);
        vertex_v = find_vertex(v);
    }
    Vertex* vertex_w = find_vertex(w);
    if (vertex_w == nullptr) {
        insert_vertex(w);
        vertex_w = find_vertex(w);
    }
    // Check if edge already exists from v to w
    Edge* current_edge = vertex_v->edge_list;
    while (current_edge != nullptr) {
        if (current_edge->destination == vertex_w) {
            return; // Edge already exists
        }
        current_edge = current_edge->next_edge;
    }
    // Insert edge from v to w
    Edge* new_edge_vw = new Edge(vertex_w, weight);
    new_edge_vw->next_edge = vertex_v->edge_list;
    vertex_v->edge_list = new_edge_vw;
    // Insert edge from w to v
    Edge* new_edge_wv = new Edge(vertex_v, weight);
    new_edge_wv->next_edge = vertex_w->edge_list;
    vertex_w->edge_list = new_edge_wv;
}

void Graph::remove_vertex(const std::string& name) {
    Vertex* prev_vertex = nullptr;
    Vertex* current_vertex = vertex_list;
    while (current_vertex != nullptr && current_vertex->name != name) {
        prev_vertex = current_vertex;
        current_vertex = current_vertex->next_vertex;
    }
    if (current_vertex == nullptr) {
        return; // Vertex not found
    }
    // Remove all edges to this vertex
    Vertex* temp_vertex = vertex_list;
    while (temp_vertex != nullptr) {
        if (temp_vertex != current_vertex) {
            remove_edge(temp_vertex->name, name);
        }
        temp_vertex = temp_vertex->next_vertex;
    }
    // Remove the vertex
    if (prev_vertex == nullptr) {
        vertex_list = current_vertex->next_vertex;
    } else {
        prev_vertex->next_vertex = current_vertex->next_vertex;
    }
    // Delete all edges of the vertex
    Edge* current_edge = current_vertex->edge_list;
    while (current_edge != nullptr) {
        Edge* temp_edge = current_edge;
        current_edge = current_edge->next_edge;
        delete temp_edge;
    }
    delete current_vertex;
}

void Graph::remove_edge(const std::string& v, const std::string& w) {
    Vertex* vertex_v = find_vertex(v);
    Vertex* vertex_w = find_vertex(w);
    if (vertex_v == nullptr || vertex_w == nullptr) {
        return; // One of the vertices does not exist
    }
    // Remove edge from v to w
    Edge* prev_edge = nullptr;
    Edge* current_edge = vertex_v->edge_list;
    while (current_edge != nullptr && current_edge->destination != vertex_w) {
        prev_edge = current_edge;
        current_edge = current_edge->next_edge;
    }
    if (current_edge != nullptr) {
        if (prev_edge == nullptr) {
            vertex_v->edge_list = current_edge->next_edge;
        } else {
            prev_edge->next_edge = current_edge->next_edge;
        }
        delete current_edge;
    }
    // Remove edge from w to v
    prev_edge = nullptr;
    current_edge = vertex_w->edge_list;
    while (current_edge != nullptr && current_edge->destination != vertex_v) {
        prev_edge = current_edge;
        current_edge = current_edge->next_edge;
    }
    if (current_edge != nullptr) {
        if (prev_edge == nullptr) {
            vertex_w->edge_list = current_edge->next_edge;
        } else {
            prev_edge->next_edge = current_edge->next_edge;
        }
        delete current_edge;
    }
}

Vertex* Graph::find_vertex(const std::string& name) const {
    Vertex* current_vertex = vertex_list;
    while (current_vertex != nullptr) {
        if (current_vertex->name == name) {
            return current_vertex;
        }
        current_vertex = current_vertex->next_vertex;
    }
    return nullptr; // Not found
}

Edge* Graph::get_edges(const std::string& v) const {
    Vertex* vertex_v = find_vertex(v);
    if (vertex_v == nullptr) {
        return nullptr; // Vertex not found
    }
    return vertex_v->edge_list;
}

int Graph::get_num_vertices() const {
    int count = 0;
    Vertex* current_vertex = vertex_list;
    while (current_vertex != nullptr) {
        count++;
        current_vertex = current_vertex->next_vertex;
    }
    return count;
}
int Graph::get_num_edges() const {
    int count = 0;
    Vertex* current_vertex = vertex_list;
    while (current_vertex != nullptr) {
        Edge* current_edge = current_vertex->edge_list;
        while (current_edge != nullptr) {
            if (current_vertex->name < current_edge->destination->name) {
                count++;
            }
            current_edge = current_edge->next_edge;
        }
        current_vertex = current_vertex->next_vertex;
    }
    return count;
}

void Graph::print_graph() const {
    Vertex* current_vertex = vertex_list;
    while (current_vertex != nullptr) {
        Edge* current_edge = current_vertex->edge_list;
        while (current_edge != nullptr) {
            if (current_vertex->name < current_edge->destination->name) {
                std::cout << current_vertex->name << " -- " 
                          << current_edge->destination->name 
                          << " [weight: " << current_edge->weight << "]" 
                          << std::endl;
            }
            current_edge = current_edge->next_edge;
        }
        current_vertex = current_vertex->next_vertex;
    }
}