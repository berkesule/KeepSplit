// Subchannel içindeki std::map<Band,double> yerine düz, bant sırasına göre dizili küçük harita. Davranış aynıdır.
#pragma once
#include <stdexcept>
#include <utility>
#include "common/LteCommon.h"
class BantHarita {
  public:
    using Oge = std::pair<Band, double>;
    using iterator = Oge*;
    iterator begin() {return d_;}
    iterator end() {return d_ + n_;}
    unsigned size() const {return n_;}
    void clear() {n_ = 0;}
    iterator find(Band b) {for (unsigned i = 0; i < n_; ++i) if (d_[i].first == b) return d_ + i; return end();}
    double& operator[](Band b) {
        unsigned i = 0;
        while (i < n_ && d_[i].first < b) ++i;
        if (i < n_ && d_[i].first == b) return d_[i].second;
        if (n_ == 12) throw std::logic_error("BantHarita: alt kanal 12 RB'den büyük");
        for (unsigned j = n_; j > i; --j) d_[j] = d_[j-1];
        ++n_; d_[i] = Oge(b, 0.0);
        return d_[i].second;
    }
  private:
    Oge d_[12];
    unsigned char n_ = 0;
};
