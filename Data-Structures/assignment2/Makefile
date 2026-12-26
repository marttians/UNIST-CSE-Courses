SRCS := circular_doubly_linked_list.cpp linked_stack.cpp array_deque.cpp main.cpp
OBJS := $(SRCS:.cpp=.o)
TARGET := main

CXX ?= g++
CXXFLAGS ?= -std=c++17 -Wall -Wextra -O2

all: $(TARGET)

$(TARGET): $(OBJS)
	$(CXX) $(CXXFLAGS) -o $@ $^

%.o: %.cpp
	$(CXX) $(CXXFLAGS) -c $< -o $@

clean:
	rm -f $(TARGET) $(OBJS)
