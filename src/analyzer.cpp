#include <algorithm>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <string>
#include <utility>
#include <vector>

struct Metrics {
    std::uint64_t comparisons = 0, swaps = 0, writes = 0;
    int found = -1;
    bool less(int a, int b) { ++comparisons; return a < b; }
    void exchange(std::vector<int>& a, int i, int j) {
        if (i != j) { std::swap(a[i], a[j]); ++swaps; writes += 2; }
    }
};

void merge_sort(std::vector<int>& a, std::vector<int>& temp, int lo, int hi, Metrics& m) {
    if (hi - lo < 2) return;
    int mid = lo + (hi - lo) / 2;
    merge_sort(a, temp, lo, mid, m);
    merge_sort(a, temp, mid, hi, m);
    int i = lo, j = mid, k = lo;
    while (i < mid && j < hi) {
        if (m.less(a[j], a[i])) temp[k++] = a[j++];
        else temp[k++] = a[i++];
    }
    while (i < mid) temp[k++] = a[i++];
    while (j < hi) temp[k++] = a[j++];
    for (int p = lo; p < hi; ++p) { a[p] = temp[p]; ++m.writes; }
}

void quick_sort(std::vector<int>& a, Metrics& m) {
    std::vector<std::pair<int,int>> pending{{0, static_cast<int>(a.size())}};
    while (!pending.empty()) {
        auto [lo, hi] = pending.back(); pending.pop_back();
        if (hi - lo < 2) continue;
        int pivot = a[lo + (hi - lo) / 2], left = lo, i = lo, right = hi;
        while (i < right) {
            if (m.less(a[i], pivot)) m.exchange(a, left++, i++);
            else if (m.less(pivot, a[i])) m.exchange(a, i, --right);
            else ++i;
        }
        if (left - lo > 1) pending.emplace_back(lo, left);
        if (hi - right > 1) pending.emplace_back(right, hi);
    }
}

void execute(const std::string& algorithm, std::vector<int>& a, int key, Metrics& m) {
    const int n = static_cast<int>(a.size());
    if (algorithm == "bubble") {
        for (int end = n; end > 1; --end) {
            bool changed = false;
            for (int i = 1; i < end; ++i) {
                if (m.less(a[i], a[i-1])) { m.exchange(a, i, i-1); changed = true; }
            }
            if (!changed) break;
        }
    } else if (algorithm == "selection") {
        for (int i = 0; i < n; ++i) {
            int best = i;
            for (int j = i+1; j < n; ++j) if (m.less(a[j], a[best])) best = j;
            m.exchange(a, i, best);
        }
    } else if (algorithm == "insertion") {
        for (int i = 1; i < n; ++i) {
            int value = a[i], j = i;
            while (j > 0 && m.less(value, a[j-1])) { a[j] = a[j-1]; ++m.writes; --j; }
            a[j] = value; ++m.writes;
        }
    } else if (algorithm == "merge") {
        std::vector<int> temp(a.size());
        merge_sort(a, temp, 0, n, m);
    } else if (algorithm == "quick") quick_sort(a, m);
    else if (algorithm == "linear") {
        for (int i = 0; i < n; ++i) {
            ++m.comparisons;
            if (a[i] == key) { m.found = i; break; }
        }
    } else if (algorithm == "binary") {
        int lo = 0, hi = n;
        while (lo < hi) {
            int mid = lo + (hi-lo)/2;
            ++m.comparisons;
            if (a[mid] == key) { m.found = mid; break; }
            if (m.less(a[mid], key)) lo = mid+1; else hi = mid;
        }
    }
}

int main(int argc, char** argv) {
    const std::vector<std::string> allowed{"bubble","selection","insertion","merge","quick","linear","binary"};
    if (argc != 2 || std::find(allowed.begin(), allowed.end(), argv[1]) == allowed.end()) return 2;
    std::string algorithm = argv[1];
    int n, key, runs;
    if (!(std::cin >> n >> key >> runs) || n < 1 || n > 10000 || runs < 1 || runs > 7) return 2;
    if (n > 3000 && (algorithm == "bubble" || algorithm == "selection" || algorithm == "insertion")) return 2;
    std::vector<int> input(n);
    for (int& value : input) if (!(std::cin >> value)) return 2;
    // Binary search operates on a sorted copy. Preparation is outside the timed region.
    if (algorithm == "binary") std::sort(input.begin(), input.end());
    std::vector<std::int64_t> times;
    std::vector<int> result;
    Metrics metrics;
    for (int run = 0; run < runs; ++run) {
        auto data = input;
        Metrics current;
        auto start = std::chrono::steady_clock::now();
        execute(algorithm, data, key, current);
        auto end = std::chrono::steady_clock::now();
        times.push_back(std::chrono::duration_cast<std::chrono::nanoseconds>(end-start).count());
        metrics = current;
        result = std::move(data);
    }
    std::sort(times.begin(), times.end());
    std::cout << "{\"algorithm\":\"" << algorithm << "\",\"elapsed_ns\":" << times[times.size()/2]
              << ",\"comparisons\":" << metrics.comparisons << ",\"swaps\":" << metrics.swaps
              << ",\"writes\":" << metrics.writes << ",\"found_index\":" << metrics.found
              << ",\"samples_ns\":[";
    for (std::size_t i=0; i<times.size(); ++i) std::cout << (i ? "," : "") << times[i];
    std::cout << "],\"preview\":[";
    for (int i=0; i<std::min(n,100); ++i) std::cout << (i ? "," : "") << result[i];
    std::cout << "]}\n";
}
