#include "segtree.h"
#include "segtreelazy.h"
#include "bst.h"
#include "blst.h"
#include <bits/stdc++.h>
#include <sys/resource.h>     // for peak memory measurement
using namespace std;
#define ll long long

int n, q;
const int oo = 1e9;
mt19937 rng;
vector<int> a;

int rnd(int l, int r) {
    return l + rng() % (r - l + 1);
}

struct Query {
    int type;   // 1 = update, 2 = query
    int l, r;
    int val;    // only used for update
};
vector<Query> queries;

// ------------------------------------------------------------
// Input generator (or loader). Generates random test by default.
// ------------------------------------------------------------
void ReadInput(int mode) {

    a.resize(n + 1);

    for (int i = 1; i <= n; i++) {
        a[i] = rnd(1, oo);
    }

    queries.reserve(q);
    for (int i = 1; i <= q; i++) {
        int type = rnd(1, 2);     // random update/query
        if(mode == 1 || mode == 2) type = 2;              // uncomment for no-update test only

        if (type == 1) {          // update
            int l = rnd(1, n);
            int r = rnd(1, n);
            if (l > r) swap(l, r);
            int val = rnd(1, oo);
            queries.push_back({1, l, r, val});
        } else {                  // query
            int l = rnd(1, n);
            int r = rnd(1, n);
            if (l > r) swap(l, r);
            queries.push_back({2, l, r, 0});
        }
    }
}

// ------------------------------------------------------------
// Baseline: classic segment tree (no updates)
// ------------------------------------------------------------
void Basic_Segtree() {
    SegTree tree(n);
    tree.build(a, 1, 1, n);
    for (int i = 1; i <= q; i++) {
        int l = queries[i-1].l;
        int r = queries[i-1].r;
        tree.get(l, r);   // output removed for benchmarking
    }
}

// ------------------------------------------------------------
// Baseline: Lazy segment tree (range update + range max)
// ------------------------------------------------------------
void Basic_SegtreeLazy() {
    LazySegTree tree(n);
    tree.build(a, 1, 1, n);
    for (int i = 1; i <= q; i++) {
        int type = queries[i-1].type;
        if (type == 1) {
            tree.update(queries[i-1].l, queries[i-1].r, queries[i-1].val);
        } else {
            tree.get(queries[i-1].l, queries[i-1].r);
        }
    }
}

// ------------------------------------------------------------
// Block Sparse Table (BST) baseline — static RMQ
// ------------------------------------------------------------
void Run_BST() {
    BST bst(n);
    bst.build(a);
    for (int i = 1; i <= q; i++) {
        bst.get(queries[i-1].l, queries[i-1].r);
    }
}

// ------------------------------------------------------------
// BLST — our proposed structure
// ------------------------------------------------------------
void Run_BLST() {
    BLST blst(n);
    blst.build(a);
    for (int i = 1; i <= q; i++) {
        if (queries[i-1].type == 1) {
            blst.update(queries[i-1].l, queries[i-1].r, queries[i-1].val);
        } else {
            blst.get(queries[i-1].l, queries[i-1].r);
        }
    }
}

// ------------------------------------------------------------
// Correctness checking: BST vs classic segtree
// ------------------------------------------------------------
void Check_No_Update() {
    SegTree tree(n);
    BST bst(n);
    bst.build(a);
    tree.build(a, 1, 1, n);

    for (int i = 1; i <= q; i++) {
        int l = queries[i-1].l;
        int r = queries[i-1].r;

        int v1 = tree.get(l, r);
        int v2 = bst.get(l, r);

        if (v1 != v2) {
            cout << "Mismatch in static query (" << l << ", " << r 
                 << "): " << v1 << " vs " << v2 << "\n";
            return;
        }
    }
}

// ------------------------------------------------------------
// Correctness checking: BLST vs LazySegTree
// ------------------------------------------------------------
void Check_Update() {
    LazySegTree tree(n);
    BLST blst(n);
    blst.build(a);
    tree.build(a, 1, 1, n);

    for (int i = 1; i <= q; i++) {
        auto &qr = queries[i-1];
        if (qr.type == 1) {
            blst.update(qr.l, qr.r, qr.val);
            tree.update(qr.l, qr.r, qr.val);
        } else {
            ll v1 = tree.get(qr.l, qr.r);
            ll v2 = blst.get(qr.l, qr.r);
            if (v1 != v2) {
                cout << "Mismatch in update query (" << qr.l << ", " << qr.r 
                     << "): " << v1 << " vs " << v2 << "\n";
                return;
            }
        }
    }
}

// ------------------------------------------------------------
// Peak memory measurement
// ------------------------------------------------------------
long long getPeakRSSKB() {
    struct rusage r;
    getrusage(RUSAGE_SELF, &r);
    return (long long)r.ru_maxrss; // KB on Linux
}

// ------------------------------------------------------------
// MAIN — supports running each DS separately to measure memory
// ------------------------------------------------------------
int main(int argc, char** argv) {
    ios_base::sync_with_stdio(false);
    cin.tie(nullptr);

    using namespace std::chrono;

    // mode:
    // 0 = correctness only
    // 1 = Basic Segtree
    // 2 = BST
    // 3 = Lazy Segtree
    // 4 = BLST
    int mode = 0;
    n = 100000000; // 1e8
    q = 1000000;   // 1e6

    unsigned long long seed = chrono::steady_clock::now().time_since_epoch().count(); // default: random

    if (argc >= 2) mode = atoi(argv[1]);
    if (argc >= 3) n = atoi(argv[2]);
    if (argc >= 4) q = atoi(argv[3]);
    if (argc >= 5) seed = strtoull(argv[4], nullptr, 10);

    rng.seed(seed);

    ReadInput(mode);

    long long rss_base = getPeakRSSKB();  // memory after loading input

    cerr << fixed << setprecision(3);
    cerr << "[Base] peak RSS after input: " << (rss_base / 1024.0) << " MB\n";

    if (mode == 0) {
        cerr << "Running correctness tests...\n";
        Check_No_Update();
        Check_Update();
        long long rss = getPeakRSSKB();
        cerr << "[Correctness] peak RAM: " << (rss / 1024.0) << " MB\n";
        return 0;
    }

    auto t0 = steady_clock::now();

    if (mode == 1) {
        cerr << "Mode 1: Basic Segtree benchmark\n";
        Basic_Segtree();
    } 
    else if (mode == 2) {
        cerr << "Mode 2: BST benchmark\n";
        Run_BST();
    }
    else if (mode == 3) {
        cerr << "Mode 3: Lazy Segtree benchmark\n";
        Basic_SegtreeLazy();
    }
    else if (mode == 4) {
        cerr << "Mode 4: BLST benchmark\n";
        Run_BLST();
    }
    else {
        cerr << "Unknown mode.\n";
        return 0;
    }

    auto t1 = steady_clock::now();
    long long rss_peak = getPeakRSSKB();

    cerr << "Time: " << duration<double>(t1 - t0).count() << " seconds\n";
    cerr << "Peak RSS total: " << (rss_peak / 1024.0) << " MB\n";
    cerr << "Approx DS memory: " << ((rss_peak - rss_base) / 1024.0) << " MB\n";

    return 0;
}
