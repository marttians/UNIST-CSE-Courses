#include <bits/stdc++.h>
#include "blst.h"
#include "segtreelazy.h"
using namespace std;

const int B = 50;

BLST::BLST(int _n) : tree(((_n + B - 1) / B)) {
    n = _n;
    a.resize(n + 1);
}

void BLST::build(vector<int>& a) {
    int m = (n + B - 1) / B; // number of blocks
    blockMax.assign(m + 1, 0);     

    for(int i = 1; i <= n; i++) {
        int blockId = (i - 1) / B + 1;
        blockMax[blockId] = max(blockMax[blockId], 1LL * a[i]);
        this->a[i] = a[i];
    }

    vector<int> init(m + 1);
    for (int i = 1; i <= m; i++) init[i] = (int)blockMax[i];
    tree.build(init, 1, 1, m);
}

void BLST::rebuild(int blockId) { // rebuild the block with id = blockId
    int start = (blockId - 1) * B + 1;
    int endd = min(blockId * B, n);

    ll _max = 0;
    for(int i = start; i <= endd; i++) {
        _max = max(_max, a[i]);
    }
    ll add = _max - blockMax[blockId];
    blockMax[blockId] = _max;
    tree.update(blockId, blockId, add); // reset the full addition to the previous value    
}

void BLST::update(int l, int r, ll val) {
    int leftBlock = (l - 1) / B + 1;
    int rightBlock = (r - 1) / B + 1;

    if(leftBlock == rightBlock) {
        for(int i = l; i <= r; i++) {
            a[i] += val;
        }
        rebuild(leftBlock);
        return;
    }
    // Left partial block
    int endLeft = leftBlock * B;
    for(int i = l; i <= endLeft; i++) {
        a[i] += val;
    }
    rebuild(leftBlock);

    // Right partial block
    int startRight = (rightBlock - 1) * B + 1;
    for(int i = startRight; i <= r; i++) {
        a[i] += val;
    }
    rebuild(rightBlock);

    // Full blocks in between
    if (leftBlock + 1 <= rightBlock - 1) {      
        tree.update(leftBlock + 1, rightBlock - 1, val);
    }
}

ll BLST::get(int l, int r) {
    int leftBlock = (l - 1) / B + 1;
    int rightBlock = (r - 1) / B + 1;

    auto fullAddOf = [&](int blockId) -> ll {
        return tree.get(blockId, blockId) - blockMax[blockId];
    };

    if(leftBlock == rightBlock) {
        ll res = 0;
        ll add = fullAddOf(leftBlock);           
        for(int i = l; i <= r; i++) {
            res = max(res, a[i] + add);         
        }
        return res;
    }

    ll res = 0, add = 0;

    // Left partial block
    int endLeft = leftBlock * B;

    add = fullAddOf(leftBlock);           
    for(int i = l; i <= endLeft; i++) {
        res = max(res, a[i] + add);        
    }


    // Right partial block
    int startRight = (rightBlock - 1) * B + 1;
 
    add = fullAddOf(rightBlock);        
    for(int i = startRight; i <= r; i++) {
        res = max(res, a[i] + add);       
    }
    // Full blocks in between
    if(leftBlock + 1 <= rightBlock - 1) {
        res = max(res, tree.get(leftBlock + 1, rightBlock - 1));
    }
    return res;
}


