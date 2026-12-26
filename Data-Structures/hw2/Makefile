CXX      = g++
CXXFLAGS = -std=gnu++17 -O2 -Wall -Wextra -DNDEBUG -Isrc

TARGET   = main
OBJS     = src/main.o src/segtree.o src/segtreelazy.o src/bst.o src/blst.o

all: $(TARGET)

# Link ra binary chính
$(TARGET): $(OBJS)
	$(CXX) $(CXXFLAGS) $^ -o $@

# ===== Compile từng file .cpp =====

src/main.o: src/main.cpp src/segtree.h src/segtreelazy.h src/bst.h src/blst.h
	$(CXX) $(CXXFLAGS) -c $< -o $@

src/segtree.o: src/segtree.cpp src/segtree.h
	$(CXX) $(CXXFLAGS) -c $< -o $@

src/segtreelazy.o: src/segtreelazy.cpp src/segtreelazy.h
	$(CXX) $(CXXFLAGS) -c $< -o $@

src/bst.o: src/bst.cpp src/bst.h
	$(CXX) $(CXXFLAGS) -c $< -o $@

src/blst.o: src/blst.cpp src/blst.h
	$(CXX) $(CXXFLAGS) -c $< -o $@

.PHONY: clean run

clean:
	rm -f *.o $(TARGET)

run: $(TARGET)
	./$(TARGET)
