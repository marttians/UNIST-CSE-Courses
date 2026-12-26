#include<bits/stdc++.h>
#include "bst.h"
#include "segtree.h"

using namespace std;

const int B = 50;

BST::BST(int _n) : tree(((_n + B - 1) / B)) {
    n = _n;
    a.resize(n + 1);
}

void BST::build(vector<int>& a) {
    int m = (n + B - 1) / B; // number of blocks
    vector<int> blockMax(m + 1, 0);
    for(int i=1; i<=n; i++) {
        int blockId = (i - 1) / B + 1;
        blockMax[blockId] = max(blockMax[blockId], a[i]);
        this->a[i] = a[i];
    }
    // Build segment tree on blockMax
    tree.build(blockMax, 1, 1, m);
}

ll BST::get(int l, int r) {
    int leftBlock = (l - 1) / B + 1;
    int rightBlock = (r - 1) / B + 1;
    if(leftBlock == rightBlock) {
        ll res = 0;
        for(int i=l; i<=r; i++) {
            res = max(res, a[i]);
        }
        return res;
    }
    // Left partial block
    ll res = 0;
    int endLeft = leftBlock * B;
    for(int i=l; i<=endLeft; i++) {
        res = max(res, a[i]);
    }
    // Right partial block
    int startRight = (rightBlock - 1) * B + 1;
    for(int i=startRight; i<=r; i++) {
        res = max(res, a[i]);
    }
    // Full blocks in between
    if(leftBlock + 1 <= rightBlock - 1) {
        res = max(res, tree.get(leftBlock + 1, rightBlock - 1));
    }
    return res;
}