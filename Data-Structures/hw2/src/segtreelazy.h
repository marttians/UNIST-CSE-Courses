#ifndef SEGTREELAZY_H
#define SEGTREELAZY_H
#include <bits/stdc++.h>
#define ll long long

struct LazySegTree {
    int n;
    std::vector<ll> st, lazy;
    LazySegTree(int _n);
    void build(std::vector<int>& a, int id, int l, int r); // build segment tree
    void down(int id); // push down lazy updates
    void update(int id, int l, int r, int pos, ll val); // point update (a[pos] = val)
    void update(int pos, ll val); // point update 
    void update(int id, int l, int r, int u, int v, ll val); // range update (a[u..v] += val)
    void update(int u, int v, ll val);  // range update
    ll get(int id, int l, int r, int u, int v); // range query max(a[u..v])
    ll get(int l, int r); // range query
};

#endif // SEGTREELAZY_H
