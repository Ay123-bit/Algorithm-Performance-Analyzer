# Algorithm Performance Analyzer

![Language distribution chart](docs/languages.svg)

Language distribution is a snapshot of the [GitHub language statistics](https://api.github.com/repos/Ay123-bit/Algorithm-Performance-Analyzer/languages), measured in code bytes.

An offline dashboard for comparing sorting and searching algorithms. A C++17 engine measures operations and runtime, while a dependency-free Python server serves the dashboard on localhost.

## Features

- Bubble, selection, insertion, merge and quick sort
- Linear and binary search with found indices
- Seeded random, sorted, reverse-sorted, nearly sorted and duplicate-heavy datasets
- Custom integer input, repeated measurements and median runtime
- Interactive charts, result tables, dataset previews and CSV export
- Automated engine and input validation tests

## Run locally

Install Python 3.10+ and a C++17 compiler such as g++ or clang++. From the repository root run

```sh
python app.py
```

Open `http://127.0.0.1:8080` in your browser. The server builds the optimized C++ engine automatically. Use `python app.py --port 8081` to choose another port. Set the `CXX` environment variable to a compiler executable if automatic detection does not find yours.

For a build without the server or to run tests

```sh
python app.py --build-only
python -m unittest discover -s tests -v
```

An independent CMake build is also available with `cmake -S . -B cmake-build` followed by `cmake --build cmake-build --config Release`. The dashboard uses its own build under `build/`.

## Measurement details

Each run starts with a fresh copy of the same input. Copying and dataset generation are outside the timed region. The engine uses a steady clock and reports the median of 1, 3, 5 or 7 runs. Memory allocation inside the sorting algorithm is included. Timing varies with hardware, compiler and system load.

Comparisons count value comparisons. Swaps count exchanges of distinct positions. Writes count assignments to the main array, including two per swap. Merge's temporary buffer writes are excluded. Binary search sorts a copy before timing and reports an index in that sorted copy. Linear search reports an index in the original input. A missing key is shown as “Not found”. Search results with duplicate keys may return any matching index.

The dashboard accepts up to 10,000 integers. Bubble, selection and insertion are limited to 3,000 to keep quadratic experiments bounded. Previews show the first 100 values. CSV export contains measurements, not the entire dataset.

## Project layout

```text
src/analyzer.cpp       C++ engine and operation counters
app.py                 Local server, dataset generation and build
web/                   Dashboard HTML, CSS and JavaScript
tests/                 Validation and engine tests
docs/legacy.cpp.txt    Original console program, preserved for reference
```

The server binds to `127.0.0.1` and is intended for local use. It has no authentication or production deployment configuration. Do not expose it directly to the internet.
