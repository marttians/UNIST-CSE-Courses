CSE221 – Homework 2
README.txt

------------------------------------------------------------
1. Short Description of the Data Structures
------------------------------------------------------------

This project benchmarks four data structures:

  • Mode 1 – Segtree (basic segment tree)
  • Mode 2 – BST: Block Segtree
  • Mode 3 – Lazy Segtree
  • Mode 4 – BLST: Block Lazy Segtree

All modes share the same testing framework. The program generates random
input (array + operations) using a fixed random seed to ensure that all four
structures are evaluated under identical conditions.

The goal is to compare runtime and memory usage across these four designs.


------------------------------------------------------------
2. Compilation Instructions
------------------------------------------------------------

To compile:

    make

This produces a single executable:

    ./main



------------------------------------------------------------
3. Execution Instructions
------------------------------------------------------------

General format:

    ./main <mode> <n> <q> <seed>

Where:

  <mode>:
      1 = Segtree
      2 = Block Segtree (BST)
      3 = Lazy Segtree
      4 = Block Lazy Segtree (BLST)

  <n>     = number of elements
  <q>     = number of operations
  <seed>  = seed for RNG (ensures reproducibility)

Commands used to produce the results in report.pdf:

    ./main 1 100000000 500000 777
    ./main 2 100000000 500000 777
    ./main 3 100000000 500000 777
    ./main 4 100000000 500000 777


------------------------------------------------------------
4. How to Reproduce the Results
------------------------------------------------------------

To reproduce all results shown in the report, simply run the four commands:

    ./main 1 100000000 500000 777
    ./main 2 100000000 500000 777
    ./main 3 100000000 500000 777
    ./main 4 100000000 500000 777

Each run prints:

  • Peak RSS memory after reading input
  • The selected mode (name of data structure)
  • Runtime (in seconds)
  • Peak RSS after building and running operations
  • Estimated memory used by the data structure

These printed values were directly used in the tables and graphs in report.pdf.


------------------------------------------------------------
5. Expected Output Format
------------------------------------------------------------

Example:

    [Base] peak RSS after input: 392.551 MB
    Mode 1: Basic Segtree benchmark
    Time: 1.488 seconds
    Peak RSS total: 3444.305 MB
    Approx DS memory: 3051.754 MB

Other modes follow the exact same format, differing only in the mode label.



------------------------------------------------------------
6. Test Cases
------------------------------------------------------------

No external test files are used.

All test data (array values and operations) are generated internally using the
given <seed> parameter. Therefore, the tuple (mode, n, q, seed) fully defines
the test and guarantees reproducibility.


