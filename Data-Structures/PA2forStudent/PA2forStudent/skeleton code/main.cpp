#include "circular_doubly_linked_list.h"
#include "linked_stack.h"
#include "array_deque.h"
#include "container_exception.h"
#include <iostream>

int main() {
    try {
        std::cout << "=== Testing CircularDoublyLinkedList ===" << std::endl;
        CircularDoublyLinkedList cdll;
        
        // Test empty
        std::cout << "Empty: " << (cdll.empty() ? "true" : "false") << std::endl;
        std::cout << "Size: " << cdll.size() << std::endl;
        
        // Test add operations
        cdll.add_front("First");
        cdll.add_back("Second");
        cdll.add_front("Zero");
        
        std::cout << "After adding elements:" << std::endl;
        std::cout << "Front: " << cdll.front() << std::endl; // Should be "Zero"
        std::cout << "Back: " << cdll.back() << std::endl;   // Should be "Second"
        std::cout << "Size: " << cdll.size() << std::endl;   // Should be 3
        
        // Test remove operations
        cdll.remove_front();
        std::cout << "After remove_front:" << std::endl;
        std::cout << "Front: " << cdll.front() << std::endl; // Should be "First"
        
        cdll.remove_back();
        std::cout << "After remove_back:" << std::endl;
        std::cout << "Back: " << cdll.back() << std::endl;   // Should be "First"
        std::cout << "Size: " << cdll.size() << std::endl;   // Should be 1

        std::cout << "\n=== Testing LinkedStack ===" << std::endl;
        LinkedStack stack;
        
        // Test empty
        std::cout << "Empty: " << (stack.empty() ? "true" : "false") << std::endl;
        std::cout << "Size: " << stack.size() << std::endl;
        
        // Test push operations
        stack.push("One");
        stack.push("Two");
        stack.push("Three");
        
        std::cout << "After pushing elements:" << std::endl;
        std::cout << "Top: " << stack.top() << std::endl;    // Should be "Three"
        std::cout << "Size: " << stack.size() << std::endl;  // Should be 3
        
        // Test pop operations
        stack.pop();
        std::cout << "After pop:" << std::endl;
        std::cout << "Top: " << stack.top() << std::endl;    // Should be "Two"
        std::cout << "Size: " << stack.size() << std::endl;  // Should be 2

        std::cout << "\n=== Testing ArrayDeque ===" << std::endl;
        ArrayDeque deque(3); // Small initial capacity to test resizing
        
        // Test empty
        std::cout << "Empty: " << (deque.empty() ? "true" : "false") << std::endl;
        std::cout << "Size: " << deque.size() << std::endl;
        
        // Test push operations
        deque.push_front("Middle");
        deque.push_front("First");
        deque.push_back("Last");
        deque.push_back("VeryLast"); // This should trigger resize
        
        std::cout << "After pushing elements:" << std::endl;
        std::cout << "Front: " << deque.front() << std::endl; // Should be "First"
        std::cout << "Back: " << deque.back() << std::endl;   // Should be "VeryLast"
        std::cout << "Size: " << deque.size() << std::endl;   // Should be 4
        
        // Test reverse
        std::cout << "\nBefore reverse:" << std::endl;
        std::cout << "Front: " << deque.front() << std::endl;
        std::cout << "Back: " << deque.back() << std::endl;
        
        deque.reverse();
        std::cout << "After reverse:" << std::endl;
        std::cout << "Front: " << deque.front() << std::endl; // Should be "VeryLast"
        std::cout << "Back: " << deque.back() << std::endl;   // Should be "First"
        
        // Test pop operations
        deque.pop_front();
        deque.pop_back();
        std::cout << "After popping front and back:" << std::endl;
        std::cout << "Size: " << deque.size() << std::endl;   // Should be 2
        
        // Clear remaining elements
        while (!deque.empty()) {
            deque.pop_front();
        }
        
        std::cout << "\n=== Testing Exception Handling ===" << std::endl;
        // This should throw ContainerEmpty exception
        deque.front();

    } catch (const ContainerException& e) {
        std::cerr << "Exception caught: " << e.what() << std::endl;
    }

    return 0;
}