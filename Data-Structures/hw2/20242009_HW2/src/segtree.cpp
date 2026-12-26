#include "segtree.h"
#include <bits/stdc++.h>

using namespace std;

SegTree::SegTree(int _n) {
    n = _n;
    st.resize(4 * n + 5);
}

void SegTree::build(vector<int>& a, int id, int l, int r) {
    if(l == r) {
        st[id] = a[l];
        return;
    }
    int mid = (l + r) / 2;
    build(a, id * 2, l, mid);
    build(a, id * 2 + 1, mid + 1, r);
    st[id] = max(st[id * 2], st[id * 2 + 1]);
}

ll SegTree::get(int id, int l, int r, int u, int v) {
    if(l > v || r < u) return 0;
    if(l >= u && r <= v) return st[id];
    int mid = (l + r) / 2;
    return max(get(id * 2, l, mid, u, v), get(id * 2 + 1, mid + 1, r, u, v));
}

ll SegTree::get(int l, int r) {
    return get(1, 1, n, l, r);
}