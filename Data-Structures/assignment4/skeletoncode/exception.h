/* You cannot modify this file */
#ifndef EXCEPTION_H
#define EXCEPTION_H

#include <exception>
#include <string>

/**
 * Base Exception class used by heap and disjoint set modules.
 * -----------------------------------------------------------
 * Provides a unified interface with a descriptive message.
 * Derived classes:
 *   - DisjointException: thrown by DisjointSet for invalid queries
 */
class Exception : public std::exception {
protected:
    std::string message;
public:
    explicit Exception(const std::string& msg) : message(msg) {}
    virtual const char* what() const noexcept override { return message.c_str(); }
};

class DisjointException : public Exception {
public:
    explicit DisjointException(const std::string& msg) : Exception(msg) {}
};

#endif
