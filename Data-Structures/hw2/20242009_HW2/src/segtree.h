#ifndef SEGTREE_H
#define SEGTREE_H
#include <bits/stdc++.h>
#define ll long long

struct SegTree {
    int n;
    std::vector<ll> st;
    SegTree(int _n);
    void build(std::vector<int>& a, int id, int l, int r); // build segment tree
    ll get(int id, int l, int r, int u, int v); // range query max(a[u..v])
    ll get(int l, int r); // range query
};

#endif // SEGTREE_H
