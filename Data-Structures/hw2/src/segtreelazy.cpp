#include<bits/stdc++.h>
#include "segtreelazy.h"
using namespace std;

LazySegTree::LazySegTree(int _n) {
    n = _n;
    st.resize(4 * n + 5);
    lazy.resize(4 * n + 5, 0);
}

void LazySegTree::build(vector<int>& a, int id, int l, int r) {
    if(l == r) {
        st[id] = a[l];
        return;
    }
    int mid = (l + r) / 2;
    build(a, id * 2, l, mid);
    build(a, id * 2 + 1, mid + 1, r);
    st[id] = max(st[id * 2], st[id * 2 + 1]);
}

void LazySegTree::down(int id) {    
    ll t = lazy[id];
    if(!t) return;
    lazy[id] = 0;
    st[id * 2] += t;
    st[id * 2 + 1] += t;
    lazy[id * 2] += t;
    lazy[id * 2 + 1] += t;  
}

void LazySegTree::update(int id, int l, int r, int pos, ll val) {
    if(l == r) {
        st[id] = val;
        return;
    }
    down(id);
    int mid = (l + r) / 2;
    if(pos <= mid) {
        update(id * 2, l, mid, pos, val);
    } else {
        update(id * 2 + 1, mid + 1, r, pos, val);
    }
    st[id] = max(st[id * 2], st[id * 2 + 1]);
}

void LazySegTree::update(int pos, ll val) {
    update(1, 1, n, pos, val);
}

void LazySegTree::update(int id, int l, int r, int u, int v, ll val) {
    if(l > v || r < u) return;
    if(l >= u && r <= v) {
        st[id] += val;
        lazy[id] += val;
        return;
    }
    down(id);
    int mid = (l + r) / 2;
    update(id * 2, l, mid, u, v, val);
    update(id * 2 + 1, mid + 1, r, u, v, val);
    st[id] = max(st[id * 2], st[id * 2 + 1]);
}

void LazySegTree::update(int u, int v, ll val) {
    update(1, 1, n, u, v, val);
}

ll LazySegTree::get(int id, int l, int r, int u, int v) {
    if(l > v || r < u) return 0;
    if(l >= u && r <= v) return st[id];
    down(id);
    int mid = (l + r) / 2;
    return max(get(id * 2, l, mid, u, v), get(id * 2 + 1, mid + 1, r, u, v));
}

ll LazySegTree::get(int l, int r) {
    return get(1, 1, n, l, r);
}