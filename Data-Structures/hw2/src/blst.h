#ifndef BLST_H
#define BLST_H
#include <bits/stdc++.h>
#include "segtreelazy.h"
#define ll long long

struct BLST {
    int n;
    LazySegTree tree;
    std::vector<ll> a;
    std::vector<ll> blockMax; // maximum value for each block
    BLST(int _n);
    void build(std::vector<int>& a); // build block lazy segment tree
    void rebuild(int blockId); // rebuild the block with id = blockId
    void update(int l, int r, ll val); // range update (a[l..r] += val)
    ll get(int l, int r); // range query max(a[l..r])
};

#endif // BLST_H
