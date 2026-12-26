#ifndef BST_H
#define BST_H
#include <bits/stdc++.h>
#include "segtree.h"
#define ll long long

struct BST {
    int n;
    SegTree tree;
    std::vector<ll> a;
    BST(int _n);
    void build(std::vector<int>& a); // build block segment tree
    ll get(int l, int r); // range query max(a[l..r])
};

#endif // BST_H
