CXX = g++
CXXFLAGS = -std=c++17 -Wall -Wextra -g
TARGET = main
OBJS = main.o reservation.o manager.o

# Default target
all: $(TARGET)

# Build the main executable
$(TARGET): $(OBJS)
	$(CXX) $(CXXFLAGS) -o $(TARGET) $(OBJS)

# Compile main.cpp
main.o: main.cpp reservation.h manager.h
	$(CXX) $(CXXFLAGS) -c main.cpp

# Compile reservation.cpp
reservation.o: reservation.cpp reservation.h
	$(CXX) $(CXXFLAGS) -c reservation.cpp

# Compile manager.cpp
manager.o: manager.cpp manager.h reservation.h
	$(CXX) $(CXXFLAGS) -c manager.cpp

# Clean up compiled files
clean:
	rm -f $(OBJS) $(TARGET)

# Rebuild everything
rebuild: clean all

.PHONY: all clean rebuild