CXX = g++
CXXFLAGS = -std=c++17 -Wall -Wextra

OBJS = graph.o simple_list.o disjoint_set.o mst.o main.o
TARGET = main

all: $(TARGET)

$(TARGET): $(OBJS)
	$(CXX) $(CXXFLAGS) -o $(TARGET) $(OBJS)

graph.o: graph.cpp graph.h
	$(CXX) $(CXXFLAGS) -c graph.cpp

simple_list.o: simple_list.cpp simple_list.h disjoint_set.h
	$(CXX) $(CXXFLAGS) -c simple_list.cpp

disjoint_set.o: disjoint_set.cpp disjoint_set.h simple_list.h exception.h
	$(CXX) $(CXXFLAGS) -c disjoint_set.cpp

mst.o: mst.cpp mst.h graph.h disjoint_set.h
	$(CXX) $(CXXFLAGS) -c mst.cpp

main.o: main.cpp graph.h mst.h disjoint_set.h
	$(CXX) $(CXXFLAGS) -c main.cpp

clean:
	rm -f $(OBJS) $(TARGET)

run: $(TARGET)
	./$(TARGET)

.PHONY: all clean run